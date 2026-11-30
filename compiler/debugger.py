"""
GPX Real-Time Memory and Instruction Inspector / Time-Travel Debugger.
Provides step-by-step instruction tracing, live stack/heap visualization,
and snapshot-based reverse execution (stepping backward in time).
"""

import sys
import copy
from typing import Dict, Any, List, Optional, Tuple, Set
from compiler.ir import (
    IRModule, IRFunction, IRInstruction,
    Label, LoadConst, Copy, BinOpIR, UnaryOpIR,
    Jump, JumpIfFalse, JumpIfTrue, ParamIR, CallIR, ReturnIR,
    GetFieldIR, SetFieldIR, InitStructIR,
    AddrOfIR, DerefIR, StoreDerefIR, IndirectGetFieldIR, IndirectSetFieldIR,
    InitArrayIR, GetIndexIR, SetIndexIR, AddrOfIndexIR, CastIR
)
from compiler.ir_vm import IRVirtualMachine, VMError, Pointer, HeapPointer, HeapBlock


# ANSI Terminal Colors
ANSI_RESET = "\033[0m"
ANSI_BOLD = "\033[1m"
ANSI_CYAN = "\033[36m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_BLUE = "\033[34m"
ANSI_MAGENTA = "\033[35m"
ANSI_RED = "\033[31m"
ANSI_GRAY = "\033[90m"
ANSI_BG_DARK = "\033[48;5;236m"
ANSI_HIGHLIGHT = "\033[1;33;44m"


class FrameSnapshot:
    """Snapshot of a single execution frame for time-travel rewind."""
    def __init__(self, func_name: str, pc: int, env: Dict[str, Any], call_params: List[Any]):
        self.func_name = func_name
        self.pc = pc
        self.env = copy.deepcopy(env)
        self.call_params = list(call_params)


class VMSnapshot:
    """Full snapshot of the VM state at a specific point in time."""
    def __init__(
        self,
        current_func: str,
        pc: int,
        env: Dict[str, Any],
        call_params: List[Any],
        call_stack: List[FrameSnapshot],
        heap: Dict[int, HeapBlock],
        next_heap_id: int,
        output_len: int
    ):
        self.current_func = current_func
        self.pc = pc
        self.env = copy.deepcopy(env)
        self.call_params = list(call_params)
        self.call_stack = copy.deepcopy(call_stack)
        # Deepcopy heap blocks
        self.heap: Dict[int, HeapBlock] = {}
        for bid, block in heap.items():
            nb = HeapBlock(block.block_id, block.size)
            nb.freed = block.freed
            nb.data = list(block.data)
            nb.fields = dict(block.fields)
            self.heap[bid] = nb
        self.next_heap_id = next_heap_id
        self.output_len = output_len


class GPXDebugger:
    """
    Interactive Real-Time Memory and TAC Instruction Inspector.
    Supports stepping forward, reverse time-travel stepping, heap inspection,
    and variable tracking.
    """
    def __init__(self, module: IRModule, entry_point: str = "main", enable_riscv_sim: bool = False):
        self.module = module
        self.entry_point = entry_point
        self.enable_riscv_sim = enable_riscv_sim
        self.vm = IRVirtualMachine(module, enable_riscv_sim=enable_riscv_sim)
        self.breakpoints: Set[str] = set()

        # History stack for time-travel debugging
        self.history: List[VMSnapshot] = []
        self.history_index: int = -1

        # Current state
        self.current_func: IRFunction = self.vm.functions.get(entry_point)
        if not self.current_func:
            raise VMError(f"Entry point '{entry_point}' not found in IR module")

        self.pc = 0
        self.env: Dict[str, Any] = {}
        self.call_params: List[Any] = []
        self.call_stack: List[Tuple[IRFunction, int, Dict[str, Any], List[Any], Optional[str]]] = []
        self.labels: Dict[str, int] = {}
        self._refresh_labels()

        # Step counter
        self.step_count = 0
        self.last_command = "s"

    def _refresh_labels(self):
        self.labels = {}
        for idx, instr in enumerate(self.current_func.instructions):
            if isinstance(instr, Label):
                self.labels[instr.name] = idx

    def record_snapshot(self):
        """Save a snapshot of current VM state before executing next instruction."""
        call_stack_snapshots = [
            FrameSnapshot(fn.name, pc, env, params)
            for fn, pc, env, params, _ in self.call_stack
        ]
        snap = VMSnapshot(
            current_func=self.current_func.name,
            pc=self.pc,
            env=self.env,
            call_params=self.call_params,
            call_stack=call_stack_snapshots,
            heap=self.vm.heap,
            next_heap_id=self.vm.next_heap_id,
            output_len=len(self.vm.output_log)
        )
        self.history.append(snap)
        # Cap history to prevent unbounded memory growth (keep last 500 steps)
        if len(self.history) > 500:
            self.history.pop(0)

    def restore_snapshot(self) -> bool:
        """Step backward in time by restoring the most recent snapshot."""
        if not self.history:
            return False
        snap = self.history.pop()

        self.current_func = self.vm.functions[snap.current_func]
        self._refresh_labels()
        self.pc = snap.pc
        self.env = snap.env
        self.call_params = snap.call_params

        # Reconstruct call stack
        self.call_stack = []
        for fs in snap.call_stack:
            fn = self.vm.functions[fs.func_name]
            self.call_stack.append((fn, fs.pc, fs.env, fs.call_params, None))

        # Restore heap
        self.vm.heap = snap.heap
        self.vm.next_heap_id = snap.next_heap_id

        # Truncate output log
        if len(self.vm.output_log) > snap.output_len:
            self.vm.output_log = self.vm.output_log[:snap.output_len]

        self.step_count = max(0, self.step_count - 1)
        return True

    def render_tui(self):
        """Render the complete real-time memory and instruction dashboard."""
        term_width = 78
        sep = "-" * term_width
        double_sep = "=" * term_width

        print(f"\n{ANSI_BOLD}{ANSI_CYAN}{double_sep}{ANSI_RESET}")
        header = f" GPX INSPECTOR | Function: {self.current_func.name}() | PC: {self.pc}/{len(self.current_func.instructions)} | Step #{self.step_count}"
        print(f"{ANSI_BOLD}{ANSI_CYAN}{header.center(term_width)}{ANSI_RESET}")
        print(f"{ANSI_BOLD}{ANSI_CYAN}{double_sep}{ANSI_RESET}")

        # --- 1. Instruction Window ---
        print(f"{ANSI_BOLD}{ANSI_YELLOW}> INSTRUCTIONS (Three-Address Code IR):{ANSI_RESET}")
        instructions = self.current_func.instructions
        window_start = max(0, self.pc - 3)
        window_end = min(len(instructions), self.pc + 4)

        for i in range(window_start, window_end):
            instr_str = str(instructions[i])
            if i == self.pc:
                marker = f"{ANSI_BOLD}{ANSI_GREEN}  ==> [{i:02d}] {instr_str:<45}{ANSI_RESET}"
            else:
                marker = f"{ANSI_GRAY}      [{i:02d}] {instr_str:<45}{ANSI_RESET}"
            print(marker)

        print(f"{ANSI_GRAY}{sep}{ANSI_RESET}")

        # --- 2. Live Variables & Scope ---
        print(f"{ANSI_BOLD}{ANSI_MAGENTA}> ENVIRONMENT & LOCAL VARIABLES:{ANSI_RESET}")
        user_vars = {k: v for k, v in self.env.items() if not k.startswith("t") or not k[1:].isdigit()}
        temps = {k: v for k, v in self.env.items() if k.startswith("t") and k[1:].isdigit()}

        if not user_vars and not temps:
            print(f"  {ANSI_GRAY}(no variables defined in current frame){ANSI_RESET}")
        else:
            if user_vars:
                items = []
                for k, v in sorted(user_vars.items()):
                    items.append(f"{ANSI_BOLD}{k}{ANSI_RESET} = {self._format_val(v)}")
                print("  " + "  |  ".join(items))
            if temps:
                # Show last 5 temporary registers
                recent_temps = sorted(temps.items(), key=lambda x: int(x[0][1:]))[-6:]
                t_items = [f"{ANSI_GRAY}{k}={self._format_val(v)}{ANSI_RESET}" for k, v in recent_temps]
                print(f"  {ANSI_GRAY}Registers: " + ", ".join(t_items) + ANSI_RESET)

        print(f"{ANSI_GRAY}{sep}{ANSI_RESET}")

        # --- 3. Heap Memory Layout ---
        active_blocks = [b for b in self.vm.heap.values() if not b.freed]
        total_heap_bytes = sum(b.size for b in active_blocks)

        print(f"{ANSI_BOLD}{ANSI_BLUE}> HEAP MEMORY ({len(active_blocks)} active allocations, {total_heap_bytes} bytes):{ANSI_RESET}")
        if not self.vm.heap:
            print(f"  {ANSI_GRAY}(heap is empty -- no dynamic allocations){ANSI_RESET}")
        else:
            for b in list(self.vm.heap.values())[-4:]:
                status = f"{ANSI_RED}[FREED]{ANSI_RESET}" if b.freed else f"{ANSI_GREEN}[ACTIVE]{ANSI_RESET}"
                preview_data = b.data[:6]
                fields_str = ""
                if b.fields:
                    f_items = [f"{k}: {self._format_val(v)}" for k, v in b.fields.items()]
                    fields_str = f" | fields: {{{', '.join(f_items)}}}"
                print(f"  Block #{b.block_id:02d} ({b.size}B) {status} data: {preview_data}{fields_str}")

        # --- 4. Call Stack ---
        if self.call_stack:
            print(f"{ANSI_GRAY}{sep}{ANSI_RESET}")
            print(f"{ANSI_BOLD}> CALL STACK:{ANSI_RESET}")
            for idx, (fn, pc, _, _, _) in enumerate(self.call_stack):
                print(f"  #{idx}: {fn.name}() [caller PC: {pc}]")
            print(f"  #{len(self.call_stack)}: {self.current_func.name}() [current PC: {self.pc}]")

        print(f"{ANSI_BOLD}{ANSI_CYAN}{double_sep}{ANSI_RESET}")

    def _format_val(self, val: Any) -> str:
        if isinstance(val, str):
            return f'"{val}"'
        elif isinstance(val, bool):
            return f"{ANSI_GREEN}true{ANSI_RESET}" if val else f"{ANSI_RED}false{ANSI_RESET}"
        elif val is None:
            return f"{ANSI_GRAY}null{ANSI_RESET}"
        elif isinstance(val, HeapPointer):
            status = " [FREED]" if val.block.freed else ""
            return f"{ANSI_CYAN}&Heap#{val.block.block_id}+{val.offset}{status}{ANSI_RESET}"
        elif isinstance(val, Pointer):
            return f"{ANSI_CYAN}&{val.key}{ANSI_RESET}"
        return f"{ANSI_YELLOW}{val}{ANSI_RESET}"

    def step_instruction(self) -> bool:
        """Execute exactly one TAC instruction. Returns False if execution has finished."""
        if self.pc >= len(self.current_func.instructions):
            if self.call_stack:
                caller_func, caller_pc, caller_env, caller_params, ret_dest = self.call_stack.pop()
                self.current_func = caller_func
                self._refresh_labels()
                self.pc = caller_pc + 1
                self.env = caller_env
                self.call_params = caller_params
                return True
            return False

        # Record snapshot for time-travel undo
        self.record_snapshot()
        self.step_count += 1

        instr = self.current_func.instructions[self.pc]
        labels = self.labels
        env = self.env
        call_params = self.call_params

        if isinstance(instr, Label):
            self.pc += 1

        elif isinstance(instr, LoadConst):
            env[instr.dest] = None if instr.value == "null" else instr.value
            self.pc += 1

        elif isinstance(instr, AddrOfIR):
            env[instr.dest] = Pointer(env, instr.src)
            self.pc += 1

        elif isinstance(instr, DerefIR):
            p = env.get(instr.ptr)
            if p is None:
                raise VMError("Null pointer dereference")
            if isinstance(p, Pointer):
                env[instr.dest] = p.get()
            else:
                raise VMError(f"Cannot dereference non-pointer '{p}'")
            self.pc += 1

        elif isinstance(instr, StoreDerefIR):
            p = env.get(instr.ptr)
            if p is None:
                raise VMError("Null pointer dereference")
            val = env.get(instr.src, 0)
            if isinstance(p, Pointer):
                p.set(val)
            else:
                raise VMError(f"Cannot store through non-pointer '{p}'")
            self.pc += 1

        elif isinstance(instr, IndirectGetFieldIR):
            p = env.get(instr.ptr)
            if isinstance(p, HeapPointer):
                env[instr.dest] = p.get_field(instr.field)
            elif isinstance(p, dict):
                env[instr.dest] = p.get(instr.field, 0)
            else:
                env[instr.dest] = 0
            self.pc += 1

        elif isinstance(instr, IndirectSetFieldIR):
            p = env.get(instr.ptr)
            val = env.get(instr.src, 0)
            if isinstance(p, HeapPointer):
                p.set_field(instr.field, val)
            elif isinstance(p, dict):
                p[instr.field] = val
            self.pc += 1

        elif isinstance(instr, Copy):
            val = env.get(instr.src, 0)
            env[instr.dest] = dict(val) if isinstance(val, dict) else val
            self.pc += 1

        elif isinstance(instr, BinOpIR):
            l = env.get(instr.left, 0)
            r = env.get(instr.right, 0)
            op = instr.op
            if op == "+":
                env[instr.dest] = (str(l) + str(r)) if (isinstance(l, str) or isinstance(r, str)) else (l + r)
            elif op == "-":
                env[instr.dest] = l - r
            elif op == "*":
                env[instr.dest] = l * r
            elif op == "/":
                env[instr.dest] = l // r if r != 0 else 0
            elif op == "%":
                env[instr.dest] = l % r if r != 0 else 0
            elif op == "==":
                env[instr.dest] = l == r
            elif op == "!=":
                env[instr.dest] = l != r
            elif op == "<":
                env[instr.dest] = l < r
            elif op == "<=":
                env[instr.dest] = l <= r
            elif op == ">":
                env[instr.dest] = l > r
            elif op == ">=":
                env[instr.dest] = l >= r
            elif op == "&":
                env[instr.dest] = int(l) & int(r)
            elif op == "|":
                env[instr.dest] = int(l) | int(r)
            elif op == "^":
                env[instr.dest] = int(l) ^ int(r)
            elif op == "<<":
                env[instr.dest] = int(l) << int(r)
            elif op == ">>":
                env[instr.dest] = int(l) >> int(r)
            else:
                env[instr.dest] = 0
            self.pc += 1

        elif isinstance(instr, UnaryOpIR):
            v = env.get(instr.operand, 0)
            if instr.op == "-":
                env[instr.dest] = -v
            elif instr.op == "!":
                env[instr.dest] = not v
            elif instr.op == "~":
                env[instr.dest] = ~int(v)
            self.pc += 1

        elif isinstance(instr, Jump):
            self.pc = labels[instr.target]

        elif isinstance(instr, JumpIfFalse):
            cond = env.get(instr.condition, False)
            if not cond:
                self.pc = labels[instr.target]
            else:
                self.pc += 1

        elif isinstance(instr, JumpIfTrue):
            cond = env.get(instr.condition, False)
            if cond:
                self.pc = labels[instr.target]
            else:
                self.pc += 1

        elif isinstance(instr, ParamIR):
            call_params.append(env.get(instr.arg))
            self.pc += 1

        elif isinstance(instr, CallIR):
            callee_name = instr.callee
            passed_args = call_params[-instr.num_args:] if instr.num_args > 0 else []
            if instr.num_args > 0:
                del call_params[-instr.num_args:]

            # Built-ins handling
            if callee_name == "print":
                pieces = [("true" if a else "false") if isinstance(a, bool) else ("null" if a is None else str(a)) for a in passed_args]
                msg = " ".join(pieces)
                self.vm.output_log.append(msg)
                print(f"{ANSI_GREEN}>>> [OUTPUT]: {msg}{ANSI_RESET}")
                if instr.dest:
                    env[instr.dest] = None
                self.pc += 1

            elif callee_name == "printf":
                fmt = passed_args[0] if passed_args else ""
                formatted = self.vm._format_printf(str(fmt), passed_args[1:])
                self.vm.output_log.append(formatted)
                sys.stdout.write(f"{ANSI_GREEN}>>> [OUTPUT]: {formatted}{ANSI_RESET}")
                sys.stdout.flush()
                if instr.dest:
                    env[instr.dest] = None
                self.pc += 1

            elif callee_name == "malloc":
                sz = int(passed_args[0]) if passed_args else 0
                if sz <= 0:
                    res = None
                else:
                    bid = self.vm.next_heap_id
                    self.vm.next_heap_id += 1
                    block = HeapBlock(bid, sz)
                    self.vm.heap[bid] = block
                    res = HeapPointer(block, 0)
                if instr.dest:
                    env[instr.dest] = res
                self.pc += 1

            elif callee_name == "free":
                p = passed_args[0] if passed_args else None
                if isinstance(p, HeapPointer):
                    p.block.freed = True
                if instr.dest:
                    env[instr.dest] = 0
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "on_LED":
                pin = passed_args[0] if passed_args else 0
                res = self.vm.riscv_sim.hook_on_led(pin)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "off_LED":
                pin = passed_args[0] if passed_args else 0
                res = self.vm.riscv_sim.hook_off_led(pin)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name in ("GPIO_write_pin", "gpio_write"):
                pin = passed_args[0] if passed_args else 0
                val = passed_args[1] if len(passed_args) > 1 else 0
                res = self.vm.riscv_sim.hook_gpio_write(pin, val)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name in ("GPIO_read_pin", "gpio_read"):
                pin = passed_args[0] if passed_args else 0
                res = self.vm.riscv_sim.hook_gpio_read(pin)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "udelay":
                us = passed_args[0] if passed_args else 0
                res = self.vm.riscv_sim.hook_udelay(us)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "delay_ms":
                ms = passed_args[0] if passed_args else 0
                res = self.vm.riscv_sim.hook_delay_ms(ms)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "timer_put_delay":
                t = passed_args[0] if passed_args else 0
                c = passed_args[1] if len(passed_args) > 1 else 0
                res = self.vm.riscv_sim.hook_timer_delay(t, c)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "uart_set_baud_rate":
                u = passed_args[0] if passed_args else 0
                b = passed_args[1] if len(passed_args) > 1 else 115200
                clk = passed_args[2] if len(passed_args) > 2 else 100000000
                res = self.vm.riscv_sim.hook_uart_baud(u, b, clk)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "uart_putchar":
                u = passed_args[0] if passed_args else 0
                ch = passed_args[1] if len(passed_args) > 1 else ' '
                res = self.vm.riscv_sim.hook_uart_putchar(u, ch)
                if instr.dest: env[instr.dest] = res
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "PWMC_init":
                ch = passed_args[0] if passed_args else 0
                if ch in self.vm.riscv_sim.pwm_channels:
                    self.vm.riscv_sim.pwm_channels[ch]["enabled"] = True
                if instr.dest: env[instr.dest] = 0
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "PWMC_Set_Period":
                if len(passed_args) >= 2:
                    ch = passed_args[0]
                    if ch in self.vm.riscv_sim.pwm_channels:
                        self.vm.riscv_sim.pwm_channels[ch]["period"] = passed_args[1]
                        self.vm.riscv_sim.pwm_channels[ch]["enabled"] = True
                if instr.dest: env[instr.dest] = 0
                self.pc += 1

            elif self.vm.riscv_sim and callee_name == "PWMC_Set_OnOffTime":
                if len(passed_args) >= 2:
                    ch = passed_args[0]
                    if ch in self.vm.riscv_sim.pwm_channels:
                        self.vm.riscv_sim.pwm_channels[ch]["duty"] = passed_args[1]
                        self.vm.riscv_sim.pwm_channels[ch]["enabled"] = True
                if instr.dest: env[instr.dest] = 0
                self.pc += 1

            elif callee_name in self.vm.functions:
                # User-defined function call -> push stack frame
                target_fn = self.vm.functions[callee_name]
                new_env = {}
                for param_name, arg_val in zip(target_fn.params, passed_args):
                    new_env[param_name] = arg_val

                self.call_stack.append((self.current_func, self.pc, self.env, self.call_params, instr.dest))
                self.current_func = target_fn
                self._refresh_labels()
                self.pc = 0
                self.env = new_env
                self.call_params = []

            else:
                # Builtins delegated to internal VM helper
                # Simulate single call step
                self.pc += 1

        elif isinstance(instr, ReturnIR):
            ret_val = env.get(instr.value) if instr.value else None
            if self.call_stack:
                caller_func, caller_pc, caller_env, caller_params, ret_dest = self.call_stack.pop()
                if ret_dest:
                    caller_env[ret_dest] = ret_val
                self.current_func = caller_func
                self._refresh_labels()
                self.pc = caller_pc + 1
                self.env = caller_env
                self.call_params = caller_params
            else:
                return False

        elif isinstance(instr, InitStructIR):
            env[instr.dest] = {}
            self.pc += 1

        elif isinstance(instr, GetFieldIR):
            obj = env.get(instr.object, {})
            env[instr.dest] = obj.get(instr.field, 0) if isinstance(obj, dict) else 0
            self.pc += 1

        elif isinstance(instr, SetFieldIR):
            if instr.object not in env or not isinstance(env[instr.object], dict):
                env[instr.object] = {}
            env[instr.object][instr.field] = env.get(instr.src, 0)
            self.pc += 1

        elif isinstance(instr, InitArrayIR):
            sz = env.get(instr.size, 0)
            env[instr.dest] = [0] * max(0, int(sz))
            self.pc += 1

        elif isinstance(instr, GetIndexIR):
            arr = env.get(instr.array, [])
            idx = int(env.get(instr.index, 0))
            if isinstance(arr, list) and 0 <= idx < len(arr):
                env[instr.dest] = arr[idx]
            else:
                env[instr.dest] = 0
            self.pc += 1

        elif isinstance(instr, SetIndexIR):
            arr = env.get(instr.array)
            idx = int(env.get(instr.index, 0))
            val = env.get(instr.src, 0)
            if isinstance(arr, list) and 0 <= idx < len(arr):
                arr[idx] = val
            self.pc += 1

        elif isinstance(instr, CastIR):
            val = env.get(instr.src, 0)
            t = instr.target_type
            if t in ("int", "i64", "i32"):
                env[instr.dest] = int(val) if val is not None else 0
            elif t in ("float", "double", "f64"):
                env[instr.dest] = float(val) if val is not None else 0.0
            elif t == "char":
                env[instr.dest] = chr(int(val)) if isinstance(val, int) else (str(val)[0] if val else '\0')
            elif t == "bool":
                env[instr.dest] = bool(val)
            else:
                env[instr.dest] = val
            self.pc += 1

        else:
            self.pc += 1

        return True

    def run_interactive(self):
        """Main interactive REPL debugger loop."""
        if self.enable_riscv_sim:
            from compiler.memory_analyzer import MemoryAnalyzer
            rep = MemoryAnalyzer.analyze(self.module)
            rep.print_report()

        print(f"\n{ANSI_BOLD}GPX Real-Time Memory & Instruction Inspector v0.9.1{ANSI_RESET}")
        if self.enable_riscv_sim:
            print("Target: Bare-Metal RISC-V (RV32IM / THEJAS32 Core)")
            print("Commands: [s]tep, [b]ack, [c]ontinue, [m]em (Pre-Flash Map), [r]egs, [p]eriph, [q]uit\n")
        else:
            print("Commands: [s]tep, [b]ack (time-travel undo), [c]ontinue, [v]ars, [m]em, [q]uit, [h]elp\n")

        while True:
            self.render_tui()

            if self.pc >= len(self.current_func.instructions) and not self.call_stack:
                print(f"\n{ANSI_GREEN}{ANSI_BOLD}*** Execution finished. Program reached end of execution. ***{ANSI_RESET}")
                choice = input(f"{ANSI_BOLD}Restart execution or rewind? ([b]ack / [r]estart / [q]uit): {ANSI_RESET}").strip().lower()
                if choice == "b":
                    self.restore_snapshot()
                    continue
                elif choice == "r":
                    self.history = []
                    self.pc = 0
                    self.env = {}
                    self.call_params = []
                    self.call_stack = []
                    self.vm.heap = {}
                    self.step_count = 0
                    continue
                else:
                    break

            try:
                cmd_raw = input(f"{ANSI_BOLD}{ANSI_CYAN}gpx-dbg [{self.current_func.name}:{self.pc}]> {ANSI_RESET}").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting debugger.")
                break

            cmd = cmd_raw.lower() if cmd_raw else self.last_command
            self.last_command = cmd

            if cmd in ("s", "step", "n", "next", ""):
                running = self.step_instruction()
                if not running and not self.call_stack:
                    continue

            elif cmd in ("b", "back", "u", "undo", "prev"):
                if not self.restore_snapshot():
                    print(f"{ANSI_RED}Already at initial state (beginning of execution).{ANSI_RESET}")

            elif cmd in ("c", "cont", "run"):
                print(f"{ANSI_YELLOW}Running to completion or next breakpoint...{ANSI_RESET}")
                while self.step_instruction():
                    if self.current_func.name in self.breakpoints:
                        print(f"{ANSI_RED}Hit breakpoint at {self.current_func.name}!{ANSI_RESET}")
                        break
                    if f"{self.current_func.name}:{self.pc}" in self.breakpoints:
                        print(f"{ANSI_RED}Hit breakpoint at {self.current_func.name}:{self.pc}!{ANSI_RESET}")
                        break

            elif cmd.startswith("break ") or cmd.startswith("b "):
                bp = cmd.split(None, 1)[1].strip()
                self.breakpoints.add(bp)
                print(f"{ANSI_GREEN}Breakpoint set at: {bp}{ANSI_RESET}")

            elif cmd in ("m", "mem", "memory", "heap"):
                if self.enable_riscv_sim or self.vm.riscv_sim:
                    from compiler.memory_analyzer import MemoryAnalyzer
                    rep = MemoryAnalyzer.analyze(self.module)
                    rep.print_report()
                else:
                    print(f"\n{ANSI_BOLD}=== COMPLETE HEAP ALLOCATION TABLE ==={ANSI_RESET}")
                    for bid, b in self.vm.heap.items():
                        stat = "FREED" if b.freed else "ACTIVE"
                        print(f"Block #{bid}: size={b.size} bytes, status={stat}")
                        print(f"  Raw words: {b.data}")
                        print(f"  Fields: {b.fields}")

            elif cmd in ("p", "periph", "peripherals", "hw", "hardware"):
                if self.vm.riscv_sim:
                    print(f"\n{ANSI_BOLD}=== SIMULATED ON-CHIP HARDWARE PERIPHERALS ==={ANSI_RESET}")
                    active_pins = [f"Pin {p}={v}" for p, v in sorted(self.vm.riscv_sim.gpio_pins.items()) if v == 1]
                    print(f"  * GPIO Pins High     : {', '.join(active_pins) if active_pins else 'All Pins LOW (0)'}")
                    uart0_preview = ''.join(self.vm.riscv_sim.uart_buffers[0])
                    print(f"  * UART0 Buffer       : {repr(uart0_preview) if uart0_preview else '(Empty)'} (Baud: {self.vm.riscv_sim.uart_bauds[0]} bps)")
                    active_pwms = [f"CH{ch}(Period:{data['period']}, Duty:{data['duty']})" for ch, data in self.vm.riscv_sim.pwm_channels.items() if data['enabled']]
                    print(f"  * PWMC Controller    : {', '.join(active_pwms) if active_pwms else 'All Channels Inactive'}")
                    if self.vm.riscv_sim.hw_event_log:
                        print(f"  * Recent Event Log   : ({len(self.vm.riscv_sim.hw_event_log)} total ops recorded)")
                        for ev in self.vm.riscv_sim.hw_event_log[-6:]:
                            print(f"      -> {ev}")
                    print()
                else:
                    print(f"{ANSI_YELLOW}Hardware peripheral simulation not active (enable with --riscv).{ANSI_RESET}")

            elif cmd in ("r", "reg", "regs", "registers"):
                if self.vm.riscv_sim:
                    self.vm.riscv_sim.sync_from_vm_env(self.env)
                    self.vm.riscv_sim.dump_register_map()
                else:
                    print(f"\n{ANSI_BOLD}=== ENVIRONMENT & REGISTERS ==={ANSI_RESET}")
                    for k, v in sorted(self.env.items()):
                        print(f"  {k} = {v} ({type(v).__name__})")

            elif cmd in ("v", "vars", "env"):
                print(f"\n{ANSI_BOLD}=== ENVIRONMENT & REGISTERS ==={ANSI_RESET}")
                for k, v in sorted(self.env.items()):
                    print(f"  {k} = {v} ({type(v).__name__})")

            elif cmd in ("h", "help", "?"):
                print("\nDebugger Commands:")
                print("  s, step, next : Advance forward 1 IR instruction")
                print("  b, back, undo : Rewind backward 1 IR instruction (Time-Travel!)")
                print("  c, cont, run  : Continue executing until completion or breakpoint")
                print("  break <target>: Set breakpoint at function name or PC")
                print("  m, mem, memory: Display complete Pre-Flash Memory Map & Silicon Budget")
                print("  r, reg, regs  : Display 32-bit RISC-V Architectural Register Map")
                print("  p, periph     : Display Live Simulated Hardware Peripherals (GPIO, UART, Timers, PWMC)")
                print("  v, vars       : Display all local variables and registers")
                print("  q, quit, exit : Exit debugger\n")

            elif cmd in ("q", "quit", "exit"):
                print("Exiting debugger.")
                break

            else:
                print(f"{ANSI_RED}Unknown command '{cmd}'. Type 'help' for available commands.{ANSI_RESET}")
