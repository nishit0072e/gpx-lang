"""
Virtual Machine / Interpreter for the GPX Three-Address Code (TAC) IR.
Executes IRModule instructions directly with stack frames and built-in functions.
"""

import os
import sys
import time
import math
from typing import Dict, Any, List, Optional
from compiler.ir import (
    IRModule, IRFunction, IRInstruction,
    Label, LoadConst, Copy, BinOpIR, UnaryOpIR,
    Jump, JumpIfFalse, JumpIfTrue, ParamIR, CallIR, ReturnIR,
    GetFieldIR, SetFieldIR, InitStructIR,
    AddrOfIR, DerefIR, StoreDerefIR, IndirectGetFieldIR, IndirectSetFieldIR,
    InitArrayIR, GetIndexIR, SetIndexIR, AddrOfIndexIR, CastIR
)


class FileHandle:
    def __init__(self, file_id: int, file_obj: Any, path: str, mode: str):
        self.file_id = file_id
        self.file_obj = file_obj
        self.path = path
        self.mode = mode
        self.closed = False

    def __repr__(self) -> str:
        status = "closed" if self.closed else "open"
        return f"<FileHandle #{self.file_id}: {self.path} ({status})>"


class VMError(Exception):
    pass


class Pointer:
    def __init__(self, container: Any, key: Any):
        self.container = container
        self.key = key

    def get(self) -> Any:
        if self.container is None:
            raise VMError("Null pointer dereference")
        if isinstance(self.container, list):
            if not isinstance(self.key, int) or self.key < 0 or self.key >= len(self.container):
                raise VMError(f"Array index out of bounds: index {self.key} for array of length {len(self.container)}")
        return self.container[self.key]

    def set(self, val: Any) -> None:
        if self.container is None:
            raise VMError("Null pointer dereference")
        if isinstance(self.container, list):
            if not isinstance(self.key, int) or self.key < 0 or self.key >= len(self.container):
                raise VMError(f"Array index out of bounds: index {self.key} for array of length {len(self.container)}")
        self.container[self.key] = val

    def __eq__(self, other: Any) -> bool:
        if other is None:
            return self.container is None
        if isinstance(other, Pointer):
            return (self.container is other.container) and (self.key == other.key)
        return False

    def __repr__(self) -> str:
        if self.container is None:
            return "null"
        return f"&{self.key}"


class HeapBlock:
    def __init__(self, block_id: int, size: int):
        self.block_id = block_id
        self.size = size
        self.freed = False
        elem_count = max(1, size)
        self.data: List[Any] = [0] * elem_count
        self.fields: Dict[str, Any] = {}


class HeapPointer(Pointer):
    def __init__(self, block: HeapBlock, offset: int = 0):
        self.block = block
        self.offset = offset
        super().__init__(container=block, key=offset)

    def get(self) -> Any:
        if self.block.freed:
            raise VMError(f"Use-after-free error: heap block #{self.block.block_id} has already been freed")
        if self.offset < 0 or self.offset >= len(self.block.data):
            raise VMError(f"Heap index out of bounds: offset {self.offset} for allocation of size {self.block.size} bytes")
        return self.block.data[self.offset]

    def set(self, val: Any) -> None:
        if self.block.freed:
            raise VMError(f"Use-after-free error: heap block #{self.block.block_id} has already been freed")
        if self.offset < 0 or self.offset >= len(self.block.data):
            raise VMError(f"Heap index out of bounds: offset {self.offset} for allocation of size {self.block.size} bytes")
        self.block.data[self.offset] = val

    def get_field(self, field: str) -> Any:
        if self.block.freed:
            raise VMError(f"Use-after-free error: heap block #{self.block.block_id} has already been freed")
        key = f"{self.offset}_{field}" if self.offset != 0 else field
        if key in self.block.fields:
            return self.block.fields[key]
        return self.block.fields.get(field, 0)

    def set_field(self, field: str, val: Any) -> None:
        if self.block.freed:
            raise VMError(f"Use-after-free error: heap block #{self.block.block_id} has already been freed")
        key = f"{self.offset}_{field}" if self.offset != 0 else field
        self.block.fields[key] = val

    def __eq__(self, other: Any) -> bool:
        if other is None:
            return False
        if isinstance(other, HeapPointer):
            return (self.block is other.block) and (self.offset == other.offset)
        return False

    def __repr__(self) -> str:
        if self.block.freed:
            return f"<dangling HeapPointer #{self.block.block_id}>"
        return f"<HeapPointer #{self.block.block_id}+{self.offset}>"


class IRVirtualMachine:
    def __init__(self, module: IRModule, enable_riscv_sim: bool = False):
        self.module = module
        self.functions: Dict[str, IRFunction] = {fn.name: fn for fn in module.functions}
        self.output_log: List[str] = []
        self.heap: Dict[int, HeapBlock] = {}
        self.next_heap_id = 1
        self.open_files: Dict[int, FileHandle] = {}
        self.next_file_id = 1
        self.globals: Dict[str, Any] = {}
        self.enable_riscv_sim = enable_riscv_sim
        self.riscv_sim = None
        if enable_riscv_sim:
            from compiler.riscv_sim import RISCVSimulator
            self.riscv_sim = RISCVSimulator()

        # 2D Turtle Graphics State (<draw.gpx>)
        self.draw_width = 300
        self.draw_height = 300
        self.draw_pen_x = 150.0
        self.draw_pen_y = 150.0
        self.draw_angle = 0.0  # 0 degrees = right / East
        self.draw_pen_down_state = True
        self.draw_pen_color = (0, 0, 0)
        self.draw_pen_size = 1
        self.draw_pixels: List[List[tuple[int, int, int]]] = [
            [(255, 255, 255) for _ in range(300)] for _ in range(300)
        ]
        self.draw_svg_elements: List[str] = []

    def run(self, entry_point: str = "main") -> Any:
        if entry_point not in self.functions:
            raise VMError(f"Entry point function '{entry_point}' not found in IR module")

        ret = self.execute_function(self.functions[entry_point], [])
        if self.riscv_sim:
            self.riscv_sim.sync_from_vm_env(self.globals, ret)
        return ret

    def execute_function(self, func: IRFunction, args: List[Any]) -> Any:
        # Create activation record / environment initialized with persistent globals
        env: Dict[str, Any] = dict(self.globals)
        for param_name, arg_val in zip(func.params, args):
            env[param_name] = arg_val

        # Pre-scan label positions
        labels: Dict[str, int] = {}
        for idx, instr in enumerate(func.instructions):
            if isinstance(instr, Label):
                labels[instr.name] = idx

        call_params: List[Any] = []
        pc = 0
        instructions = func.instructions

        while pc < len(instructions):
            instr = instructions[pc]
            if self.riscv_sim:
                self.riscv_sim.minstret += 1
                self.riscv_sim.mcycle += 1
                self.riscv_sim.pc += 4

            if isinstance(instr, Label):
                pc += 1

            elif isinstance(instr, LoadConst):
                if instr.value == "null":
                    env[instr.dest] = None
                else:
                    env[instr.dest] = instr.value
                pc += 1

            elif isinstance(instr, AddrOfIR):
                if "." in instr.src:
                    parts = instr.src.split(".")
                    cur = env.get(parts[0])
                    if isinstance(cur, Pointer):
                        cur = cur.get()
                    for p in parts[1:-1]:
                        if isinstance(cur, dict):
                            cur = cur.get(p)
                    env[instr.dest] = Pointer(cur, parts[-1])
                else:
                    env[instr.dest] = Pointer(env, instr.src)
                pc += 1

            elif isinstance(instr, DerefIR):
                p = env.get(instr.ptr)
                if p is None:
                    raise VMError("Null pointer dereference")
                if isinstance(p, Pointer):
                    env[instr.dest] = p.get()
                else:
                    raise VMError(f"Cannot dereference non-pointer '{p}'")
                pc += 1

            elif isinstance(instr, StoreDerefIR):
                p = env.get(instr.ptr)
                if p is None:
                    raise VMError("Null pointer dereference")
                val = env.get(instr.src, 0)
                if isinstance(val, dict):
                    val = dict(val)
                if isinstance(p, Pointer):
                    p.set(val)
                else:
                    raise VMError(f"Cannot store through non-pointer '{p}'")
                pc += 1

            elif isinstance(instr, IndirectGetFieldIR):
                p = env.get(instr.ptr)
                if p is None or p == 0:
                    raise VMError("Null pointer dereference")
                if isinstance(p, HeapPointer):
                    env[instr.dest] = p.get_field(instr.field)
                elif isinstance(p, Pointer):
                    obj = p.get()
                    if isinstance(obj, dict):
                        env[instr.dest] = obj.get(instr.field, 0)
                    else:
                        env[instr.dest] = 0
                elif isinstance(p, dict):
                    env[instr.dest] = p.get(instr.field, 0)
                else:
                    raise VMError(f"Cannot access field '{instr.field}' on non-pointer '{p}'")
                pc += 1

            elif isinstance(instr, IndirectSetFieldIR):
                p = env.get(instr.ptr)
                if p is None or p == 0:
                    raise VMError("Null pointer dereference")
                val = env.get(instr.src, 0)
                if isinstance(val, dict):
                    val = dict(val)
                if isinstance(p, HeapPointer):
                    p.set_field(instr.field, val)
                elif isinstance(p, Pointer):
                    obj = p.get()
                    if isinstance(obj, dict):
                        obj[instr.field] = val
                    else:
                        raise VMError(f"Cannot set field '{instr.field}' on non-struct object '{obj}'")
                elif isinstance(p, dict):
                    p[instr.field] = val
                else:
                    raise VMError(f"Cannot set field '{instr.field}' on non-pointer '{p}'")
                pc += 1

            elif isinstance(instr, Copy):
                val = env.get(instr.src, 0)
                if isinstance(val, dict):
                    env[instr.dest] = dict(val)
                elif isinstance(val, list):
                    env[instr.dest] = list(val)
                else:
                    env[instr.dest] = val
                pc += 1

            elif isinstance(instr, CastIR):
                val = env.get(instr.src)
                target = instr.target_type
                res = val
                if target in ("int", "int64", "long", "short", "byte"):
                    if isinstance(val, (int, float)):
                        res = int(val)
                    elif isinstance(val, str):
                        if len(val) == 1:
                            res = ord(val)
                        else:
                            try:
                                res = int(val)
                            except ValueError:
                                res = 0
                    elif isinstance(val, bool):
                        res = 1 if val else 0
                    elif isinstance(val, HeapPointer):
                        res = val.block.block_id * 1000 + val.offset
                    elif val is None:
                        res = 0
                    else:
                        res = 0
                elif target in ("double", "float"):
                    if isinstance(val, (int, float)):
                        res = float(val)
                    elif isinstance(val, str):
                        try:
                            res = float(val)
                        except ValueError:
                            res = 0.0
                    elif isinstance(val, bool):
                        res = 1.0 if val else 0.0
                    elif val is None:
                        res = 0.0
                    else:
                        res = 0.0
                elif target in ("char",):
                    if isinstance(val, int):
                        res = chr(val % 256)
                    elif isinstance(val, str):
                        res = val[:1] if val else "\0"
                    else:
                        res = "\0"
                elif target in ("bool",):
                    res = bool(val)
                elif target.startswith("*") or target == "string":
                    if val == 0 or val is None:
                        res = None
                    else:
                        res = val
                else:
                    res = val
                env[instr.dest] = res
                pc += 1

            elif isinstance(instr, InitArrayIR):
                default_val = 0.0 if instr.elem_type in ("float", "double") else (False if instr.elem_type == "bool" else 0)
                env[instr.dest] = [default_val] * instr.size
                pc += 1

            elif isinstance(instr, GetIndexIR):
                arr = env.get(instr.array)
                idx = env.get(instr.index)
                if isinstance(arr, str):
                    if not isinstance(idx, int) or idx < 0 or idx >= len(arr):
                        raise VMError(f"String index out of bounds: index {idx} for string of length {len(arr)}")
                    env[instr.dest] = arr[idx]
                    pc += 1
                    continue
                if isinstance(arr, HeapPointer):
                    if not isinstance(idx, int):
                        raise VMError(f"Heap pointer index must be integer, got {type(idx)}")
                    ptr = HeapPointer(arr.block, arr.offset + idx)
                    env[instr.dest] = ptr.get()
                    pc += 1
                    continue
                if isinstance(arr, Pointer) and isinstance(arr.container, list):
                    if not isinstance(idx, int):
                        raise VMError(f"Pointer index must be integer, got {type(idx)}")
                    ptr = Pointer(arr.container, arr.key + idx)
                    env[instr.dest] = ptr.get()
                    pc += 1
                    continue
                if arr is None or not isinstance(arr, list):
                    raise VMError(f"Cannot index non-array '{arr}'")
                if not isinstance(idx, int) or idx < 0 or idx >= len(arr):
                    raise VMError(f"Array index out of bounds: index {idx} for array of length {len(arr)}")
                env[instr.dest] = arr[idx]
                pc += 1

            elif isinstance(instr, SetIndexIR):
                arr = env.get(instr.array)
                idx = env.get(instr.index)
                val = env.get(instr.src)
                if isinstance(val, dict):
                    val = dict(val)
                elif isinstance(val, list):
                    val = list(val)

                if isinstance(arr, HeapPointer):
                    if not isinstance(idx, int):
                        raise VMError(f"Heap pointer index must be integer, got {type(idx)}")
                    ptr = HeapPointer(arr.block, arr.offset + idx)
                    ptr.set(val)
                    pc += 1
                    continue
                if isinstance(arr, Pointer) and isinstance(arr.container, list):
                    if not isinstance(idx, int):
                        raise VMError(f"Pointer index must be integer, got {type(idx)}")
                    ptr = Pointer(arr.container, arr.key + idx)
                    ptr.set(val)
                    pc += 1
                    continue
                if arr is None or not isinstance(arr, list):
                    raise VMError(f"Cannot index non-array '{arr}'")
                if not isinstance(idx, int) or idx < 0 or idx >= len(arr):
                    raise VMError(f"Array index out of bounds: index {idx} for array of length {len(arr)}")
                arr[idx] = val
                pc += 1

            elif isinstance(instr, AddrOfIndexIR):
                arr = env.get(instr.array)
                idx = env.get(instr.index)
                if not isinstance(idx, int):
                    raise VMError(f"Array index must be integer, got {type(idx)}")
                if isinstance(arr, HeapPointer):
                    env[instr.dest] = HeapPointer(arr.block, arr.offset + idx)
                elif isinstance(arr, Pointer) and isinstance(arr.container, list):
                    env[instr.dest] = Pointer(arr.container, arr.key + idx)
                elif isinstance(arr, list):
                    if idx < 0 or idx >= len(arr):
                        raise VMError(f"Array index out of bounds: index {idx} for array of length {len(arr)}")
                    env[instr.dest] = Pointer(arr, idx)
                else:
                    raise VMError(f"Cannot take address of element in non-array '{arr}'")
                pc += 1

            elif isinstance(instr, InitStructIR):
                env[instr.dest] = {}
                pc += 1

            elif isinstance(instr, GetFieldIR):
                if "." in instr.object:
                    parts = instr.object.split(".")
                    cur = env.get(parts[0], {})
                    if isinstance(cur, Pointer):
                        cur = cur.get()
                    for p in parts[1:]:
                        if isinstance(cur, dict):
                            cur = cur.get(p, {})
                        else:
                            cur = {}
                    if isinstance(cur, dict):
                        env[instr.dest] = cur.get(instr.field, 0)
                    else:
                        env[instr.dest] = 0
                else:
                    obj = env.get(instr.object, {})
                    if isinstance(obj, Pointer):
                        obj = obj.get()
                    if isinstance(obj, dict):
                        env[instr.dest] = obj.get(instr.field, 0)
                    else:
                        env[instr.dest] = 0
                pc += 1

            elif isinstance(instr, SetFieldIR):
                val = env.get(instr.src, 0)
                if isinstance(val, dict):
                    val = dict(val)
                if "." in instr.object:
                    parts = instr.object.split(".")
                    cur = env.get(parts[0])
                    if isinstance(cur, Pointer):
                        cur = cur.get()
                    if not isinstance(cur, dict):
                        cur = {}
                        env[parts[0]] = cur
                    for p in parts[1:-1]:
                        if p not in cur or not isinstance(cur[p], dict):
                            cur[p] = {}
                        cur = cur[p]
                    last_key = parts[-1]
                    if last_key not in cur or not isinstance(cur[last_key], dict):
                        cur[last_key] = {}
                    cur[last_key][instr.field] = val
                else:
                    if instr.object not in env or not isinstance(env[instr.object], dict):
                        env[instr.object] = {}
                    env[instr.object][instr.field] = val
                pc += 1

            elif isinstance(instr, BinOpIR):
                left_val = env.get(instr.left, 0)
                right_val = env.get(instr.right, 0)
                op = instr.op

                if op == "+":
                    if isinstance(left_val, str) or isinstance(right_val, str):
                        l_str = "" if left_val is None else str(left_val)
                        r_str = "" if right_val is None else str(right_val)
                        res = l_str + r_str
                    else:
                        res = left_val + right_val
                elif op == "-":
                    res = left_val - right_val
                elif op == "*":
                    res = left_val * right_val
                elif op == "/":
                    if right_val == 0:
                        raise VMError("Division by zero")
                    if isinstance(left_val, float) or isinstance(right_val, float):
                        res = left_val / right_val
                    else:
                        res = left_val // right_val
                elif op == "%":
                    if right_val == 0:
                        raise VMError("Modulo by zero")
                    res = left_val % right_val
                elif op == "==":
                    if (left_val is None and right_val == 0) or (right_val is None and left_val == 0):
                        res = True
                    else:
                        res = left_val == right_val
                elif op == "!=":
                    if (left_val is None and right_val == 0) or (right_val is None and left_val == 0):
                        res = False
                    else:
                        res = left_val != right_val
                elif op == "<":
                    res = left_val < right_val
                elif op == "<=":
                    res = left_val <= right_val
                elif op == ">":
                    res = left_val > right_val
                elif op == ">=":
                    res = left_val >= right_val
                elif op == "&&":
                    res = bool(left_val) and bool(right_val)
                elif op == "||":
                    res = bool(left_val) or bool(right_val)
                elif op == "&":
                    res = int(left_val) & int(right_val)
                elif op == "|":
                    res = int(left_val) | int(right_val)
                elif op == "^":
                    res = int(left_val) ^ int(right_val)
                elif op == "<<":
                    res = int(left_val) << int(right_val)
                elif op == ">>":
                    res = int(left_val) >> int(right_val)
                else:
                    raise VMError(f"Unsupported binary operator in VM: {op}")

                env[instr.dest] = res
                pc += 1

            elif isinstance(instr, UnaryOpIR):
                val = env.get(instr.src, 0)
                if instr.op == "-":
                    res = -val
                elif instr.op == "!":
                    res = not val
                elif instr.op == "~":
                    res = ~int(val)
                else:
                    raise VMError(f"Unsupported unary operator in VM: {instr.op}")
                env[instr.dest] = res
                pc += 1

            elif isinstance(instr, Jump):
                if instr.target not in labels:
                    raise VMError(f"Unknown jump target: {instr.target}")
                pc = labels[instr.target]

            elif isinstance(instr, JumpIfFalse):
                cond_val = env.get(instr.condition, False)
                if not cond_val:
                    if instr.target not in labels:
                        raise VMError(f"Unknown jump target: {instr.target}")
                    pc = labels[instr.target]
                else:
                    pc += 1

            elif isinstance(instr, JumpIfTrue):
                cond_val = env.get(instr.condition, False)
                if cond_val:
                    if instr.target not in labels:
                        raise VMError(f"Unknown jump target: {instr.target}")
                    pc = labels[instr.target]
                else:
                    pc += 1

            elif isinstance(instr, ParamIR):
                call_params.append(env.get(instr.arg))
                pc += 1

            elif isinstance(instr, CallIR):
                callee_name = instr.callee
                # Pass collected arguments
                passed_args = call_params[-instr.num_args:] if instr.num_args > 0 else []
                # Remove them from parameter buffer
                if instr.num_args > 0:
                    del call_params[-instr.num_args:]

                # Built-in print (variadic: prints all arguments space-separated)
                if callee_name == "print":
                    formatted_pieces = []
                    for arg in passed_args:
                        if isinstance(arg, bool):
                            formatted_pieces.append("true" if arg else "false")
                        elif arg is None:
                            formatted_pieces.append("null")
                        else:
                            formatted_pieces.append(str(arg))
                    log_val = " ".join(formatted_pieces)
                    self.output_log.append(log_val)
                    print(log_val)
                    if instr.dest:
                        env[instr.dest] = None
                # Built-in printf
                elif callee_name == "printf":
                    fmt_str = passed_args[0] if passed_args else ""
                    formatted = self._format_printf(str(fmt_str), passed_args[1:])
                    self.output_log.append(formatted)
                    sys.stdout.write(formatted)
                    sys.stdout.flush()
                    if instr.dest:
                        env[instr.dest] = None
                elif callee_name in ("strlen", "str_len"):
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    res = len(s)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_concat":
                    s1 = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    s2 = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    res = s1 + s2
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "substr":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    start = int(passed_args[1]) if len(passed_args) > 1 else 0
                    length = int(passed_args[2]) if len(passed_args) > 2 else len(s)
                    if start < 0:
                        start = 0
                    if start > len(s):
                        res = ""
                    else:
                        res = s[start:start + length]
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_char_at":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    idx = int(passed_args[1]) if len(passed_args) > 1 else 0
                    if idx < 0 or idx >= len(s):
                        raise VMError(f"String index out of bounds in str_char_at: index {idx} for string of length {len(s)}")
                    res = s[idx]
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_contains":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    sub = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    res = sub in s
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_starts_with":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    prefix = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    res = s.startswith(prefix)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_ends_with":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    suffix = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    res = s.endswith(suffix)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_index_of":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    sub = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    try:
                        res = s.index(sub)
                    except ValueError:
                        res = -1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name in ("int_to_str", "str_from_int"):
                    val = passed_args[0] if passed_args else 0
                    res = str(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_to_int":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else "0"
                    try:
                        res = int(s.strip())
                    except ValueError:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_to_upper":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    res = s.upper()
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_to_lower":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    res = s.lower()
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_trim":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    res = s.strip()
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_cmp":
                    s1 = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    s2 = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    res = (s1 > s2) - (s1 < s2)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "char_to_str":
                    ch = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    res = ch
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_repeat":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    count = int(passed_args[1]) if len(passed_args) > 1 else 0
                    res = s * max(0, count)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "str_replace":
                    s = str(passed_args[0]) if passed_args and passed_args[0] is not None else ""
                    old_sub = str(passed_args[1]) if len(passed_args) > 1 and passed_args[1] is not None else ""
                    new_sub = str(passed_args[2]) if len(passed_args) > 2 and passed_args[2] is not None else ""
                    res = s.replace(old_sub, new_sub)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "malloc":
                    sz = int(passed_args[0]) if passed_args else 0
                    if sz <= 0:
                        res = None
                    else:
                        block_id = self.next_heap_id
                        self.next_heap_id += 1
                        block = HeapBlock(block_id, sz)
                        self.heap[block_id] = block
                        res = HeapPointer(block, 0)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "calloc":
                    num = int(passed_args[0]) if passed_args else 0
                    sz = int(passed_args[1]) if len(passed_args) > 1 else 0
                    total = num * sz
                    if total <= 0:
                        res = None
                    else:
                        block_id = self.next_heap_id
                        self.next_heap_id += 1
                        block = HeapBlock(block_id, total)
                        self.heap[block_id] = block
                        res = HeapPointer(block, 0)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "realloc":
                    old_p = passed_args[0] if passed_args else None
                    new_sz = int(passed_args[1]) if len(passed_args) > 1 else 0
                    if old_p is None:
                        if new_sz <= 0:
                            res = None
                        else:
                            block_id = self.next_heap_id
                            self.next_heap_id += 1
                            block = HeapBlock(block_id, new_sz)
                            self.heap[block_id] = block
                            res = HeapPointer(block, 0)
                    elif new_sz <= 0:
                        if isinstance(old_p, HeapPointer):
                            if old_p.block.freed:
                                raise VMError(f"Double-free error in realloc(): heap block #{old_p.block.block_id} already freed")
                            old_p.block.freed = True
                            self.heap.pop(old_p.block.block_id, None)
                        res = None
                    else:
                        if not isinstance(old_p, HeapPointer):
                            raise VMError(f"Invalid pointer passed to realloc(): {old_p}")
                        if old_p.block.freed:
                            raise VMError(f"Use-after-free error in realloc(): heap block #{old_p.block.block_id} already freed")
                        block_id = self.next_heap_id
                        self.next_heap_id += 1
                        new_block = HeapBlock(block_id, new_sz)
                        min_words = min(len(old_p.block.data), len(new_block.data))
                        for i in range(min_words):
                            new_block.data[i] = old_p.block.data[i]
                        new_block.fields = dict(old_p.block.fields)
                        old_p.block.freed = True
                        self.heap.pop(old_p.block.block_id, None)
                        self.heap[block_id] = new_block
                        res = HeapPointer(new_block, 0)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "free":
                    p = passed_args[0] if passed_args else None
                    if p is not None:
                        if not isinstance(p, HeapPointer):
                            raise VMError(f"Invalid pointer passed to free(): '{p}'")
                        if p.block.freed:
                            raise VMError(f"Double-free error: heap block #{p.block.block_id} has already been freed")
                        p.block.freed = True
                        self.heap.pop(p.block.block_id, None)
                    if instr.dest:
                        env[instr.dest] = 0
                elif callee_name == "memcpy":
                    dst_p = passed_args[0] if passed_args else None
                    src_p = passed_args[1] if len(passed_args) > 1 else None
                    n = int(passed_args[2]) if len(passed_args) > 2 else 0
                    if isinstance(dst_p, HeapPointer) and isinstance(src_p, HeapPointer):
                        if dst_p.block.freed or src_p.block.freed:
                            raise VMError("Use-after-free in memcpy()")
                        for i in range(min(n, len(src_p.block.data) - src_p.offset, len(dst_p.block.data) - dst_p.offset)):
                            dst_p.block.data[dst_p.offset + i] = src_p.block.data[src_p.offset + i]
                        dst_p.block.fields.update(dict(src_p.block.fields))
                    res = dst_p
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "memset":
                    dst_p = passed_args[0] if passed_args else None
                    val = int(passed_args[1]) if len(passed_args) > 1 else 0
                    n = int(passed_args[2]) if len(passed_args) > 2 else 0
                    if isinstance(dst_p, HeapPointer):
                        if dst_p.block.freed:
                            raise VMError("Use-after-free in memset()")
                        for i in range(min(n, len(dst_p.block.data) - dst_p.offset)):
                            dst_p.block.data[dst_p.offset + i] = val
                        if val == 0:
                            dst_p.block.fields.clear()
                    res = dst_p
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "memcmp":
                    p1 = passed_args[0] if passed_args else None
                    p2 = passed_args[1] if len(passed_args) > 1 else None
                    n = int(passed_args[2]) if len(passed_args) > 2 else 0
                    res = 0
                    if isinstance(p1, HeapPointer) and isinstance(p2, HeapPointer):
                        for i in range(n):
                            v1 = p1.block.data[p1.offset + i] if (p1.offset + i) < len(p1.block.data) else 0
                            v2 = p2.block.data[p2.offset + i] if (p2.offset + i) < len(p2.block.data) else 0
                            if v1 != v2:
                                res = (v1 > v2) - (v1 < v2)
                                break
                    elif isinstance(p1, str) and isinstance(p2, str):
                        sub1 = p1[:n]
                        sub2 = p2[:n]
                        res = (sub1 > sub2) - (sub1 < sub2)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "fopen":
                    path = str(passed_args[0]) if passed_args else ""
                    mode = str(passed_args[1]) if len(passed_args) > 1 else "r"
                    try:
                        open_mode = mode if ("b" in mode or "t" in mode) else (mode + "t")
                        f = open(path, open_mode, encoding=None if "b" in mode else "utf-8", errors=None if "b" in mode else "replace")
                        fid = self.next_file_id
                        self.next_file_id += 1
                        handle = FileHandle(fid, f, path, mode)
                        self.open_files[fid] = handle
                        res = handle
                    except Exception:
                        res = None
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "fclose":
                    handle = passed_args[0] if passed_args else None
                    if isinstance(handle, FileHandle) and not handle.closed:
                        try:
                            handle.file_obj.close()
                            handle.closed = True
                            self.open_files.pop(handle.file_id, None)
                            res = 0
                        except Exception:
                            res = -1
                    else:
                        res = -1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "fread":
                    buf = passed_args[0] if passed_args else None
                    sz = int(passed_args[1]) if len(passed_args) > 1 else 0
                    count = int(passed_args[2]) if len(passed_args) > 2 else 0
                    handle = passed_args[3] if len(passed_args) > 3 else None
                    total_bytes = sz * count
                    read_items = 0
                    if isinstance(handle, FileHandle) and not handle.closed and total_bytes > 0:
                        try:
                            data = handle.file_obj.read(total_bytes)
                            data_bytes = data.encode("utf-8") if isinstance(data, str) else data
                            if isinstance(buf, HeapPointer) and not buf.block.freed:
                                for i, b in enumerate(data_bytes):
                                    if buf.offset + i < len(buf.block.data):
                                        buf.block.data[buf.offset + i] = b
                            read_items = len(data_bytes) // sz if sz > 0 else 0
                        except Exception:
                            read_items = 0
                    if instr.dest:
                        env[instr.dest] = read_items
                elif callee_name == "fwrite":
                    buf = passed_args[0] if passed_args else None
                    sz = int(passed_args[1]) if len(passed_args) > 1 else 0
                    count = int(passed_args[2]) if len(passed_args) > 2 else 0
                    handle = passed_args[3] if len(passed_args) > 3 else None
                    total_bytes = sz * count
                    written_items = 0
                    if isinstance(handle, FileHandle) and not handle.closed and total_bytes > 0:
                        try:
                            if isinstance(buf, str):
                                raw_bytes = buf.encode("utf-8")[:total_bytes]
                            elif isinstance(buf, HeapPointer) and not buf.block.freed:
                                raw_bytes = bytes(buf.block.data[buf.offset : buf.offset + total_bytes])
                            else:
                                raw_bytes = b""
                            if "b" in handle.mode:
                                handle.file_obj.write(raw_bytes)
                            else:
                                handle.file_obj.write(raw_bytes.decode("utf-8", errors="replace"))
                            written_items = len(raw_bytes) // sz if sz > 0 else 0
                        except Exception:
                            written_items = 0
                    if instr.dest:
                        env[instr.dest] = written_items
                elif callee_name == "fseek":
                    handle = passed_args[0] if passed_args else None
                    offset = int(passed_args[1]) if len(passed_args) > 1 else 0
                    whence = int(passed_args[2]) if len(passed_args) > 2 else 0
                    if isinstance(handle, FileHandle) and not handle.closed:
                        try:
                            handle.file_obj.seek(offset, whence)
                            res = 0
                        except Exception:
                            res = -1
                    else:
                        res = -1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "ftell":
                    handle = passed_args[0] if passed_args else None
                    if isinstance(handle, FileHandle) and not handle.closed:
                        try:
                            res = handle.file_obj.tell()
                        except Exception:
                            res = -1
                    else:
                        res = -1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "feof":
                    handle = passed_args[0] if passed_args else None
                    res = 0
                    if isinstance(handle, FileHandle) and not handle.closed:
                        try:
                            cur = handle.file_obj.tell()
                            handle.file_obj.seek(0, os.SEEK_END)
                            end_pos = handle.file_obj.tell()
                            handle.file_obj.seek(cur, os.SEEK_SET)
                            res = 1 if cur >= end_pos else 0
                        except Exception:
                            res = 1
                    else:
                        res = 1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "fflush":
                    handle = passed_args[0] if passed_args else None
                    if isinstance(handle, FileHandle) and not handle.closed:
                        try:
                            handle.file_obj.flush()
                            res = 0
                        except Exception:
                            res = -1
                    else:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "read_file":
                    path = str(passed_args[0]) if passed_args else ""
                    try:
                        with open(path, "r", encoding="utf-8", errors="replace") as f:
                            res = f.read()
                    except Exception:
                        res = ""
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "write_file":
                    path = str(passed_args[0]) if passed_args else ""
                    content = str(passed_args[1]) if len(passed_args) > 1 else ""
                    try:
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(content)
                        res = 1
                    except Exception:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "append_file":
                    path = str(passed_args[0]) if passed_args else ""
                    content = str(passed_args[1]) if len(passed_args) > 1 else ""
                    try:
                        with open(path, "a", encoding="utf-8") as f:
                            f.write(content)
                        res = 1
                    except Exception:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "file_exists":
                    path = str(passed_args[0]) if passed_args else ""
                    res = 1 if os.path.exists(path) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "file_remove":
                    path = str(passed_args[0]) if passed_args else ""
                    try:
                        if os.path.exists(path):
                            os.remove(path)
                            res = 0
                        else:
                            res = -1
                    except Exception:
                        res = -1
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sqrt":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.sqrt(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "pow":
                    base = float(passed_args[0]) if passed_args else 0.0
                    exp = float(passed_args[1]) if len(passed_args) > 1 else 0.0
                    res = math.pow(base, exp)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "abs":
                    val = int(passed_args[0]) if passed_args else 0
                    res = abs(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "fabs":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.fabs(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "floor":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = float(math.floor(val))
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "ceil":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = float(math.ceil(val))
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "round":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = float(round(val))
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sin":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.sin(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "cos":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.cos(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "tan":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.tan(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "log":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.log(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "exp":
                    val = float(passed_args[0]) if passed_args else 0.0
                    res = math.exp(val)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "min":
                    a = float(passed_args[0]) if passed_args else 0.0
                    b = float(passed_args[1]) if len(passed_args) > 1 else 0.0
                    res = min(a, b)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "max":
                    a = float(passed_args[0]) if passed_args else 0.0
                    b = float(passed_args[1]) if len(passed_args) > 1 else 0.0
                    res = max(a, b)
                    if instr.dest:
                        env[instr.dest] = res
                # --- 2D Turtle & Canvas Graphics (<draw.gpx>) ---
                elif callee_name == "draw_init":
                    w = int(passed_args[0]) if passed_args else 300
                    h = int(passed_args[1]) if len(passed_args) > 1 else 300
                    self.draw_width = max(1, w)
                    self.draw_height = max(1, h)
                    self.draw_pen_x = float(self.draw_width // 2)
                    self.draw_pen_y = float(self.draw_height // 2)
                    self.draw_angle = 0.0
                    self.draw_pen_down_state = True
                    self.draw_pen_color = (0, 0, 0)
                    self.draw_pen_size = 1
                    self.draw_pixels = [[(255, 255, 255) for _ in range(self.draw_width)] for _ in range(self.draw_height)]
                    self.draw_svg_elements = []
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_clear":
                    r = int(passed_args[0]) if passed_args else 255
                    g = int(passed_args[1]) if len(passed_args) > 1 else 255
                    b = int(passed_args[2]) if len(passed_args) > 2 else 255
                    color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
                    self.draw_pixels = [[color for _ in range(self.draw_width)] for _ in range(self.draw_height)]
                    self.draw_svg_elements = []
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_set_pen":
                    r = int(passed_args[0]) if passed_args else 0
                    g = int(passed_args[1]) if len(passed_args) > 1 else 0
                    b = int(passed_args[2]) if len(passed_args) > 2 else 0
                    sz = int(passed_args[3]) if len(passed_args) > 3 else 1
                    self.draw_pen_color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
                    self.draw_pen_size = max(1, sz)
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_pen_up":
                    self.draw_pen_down_state = False
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_pen_down":
                    self.draw_pen_down_state = True
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_forward":
                    dist = float(passed_args[0]) if passed_args else 0.0
                    rad = math.radians(self.draw_angle)
                    new_x = self.draw_pen_x + dist * math.cos(rad)
                    new_y = self.draw_pen_y + dist * math.sin(rad)
                    if self.draw_pen_down_state:
                        self._draw_line_raster(int(self.draw_pen_x), int(self.draw_pen_y), int(new_x), int(new_y), self.draw_pen_color)
                        c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                        self.draw_svg_elements.append(f'<line x1="{self.draw_pen_x:.1f}" y1="{self.draw_pen_y:.1f}" x2="{new_x:.1f}" y2="{new_y:.1f}" stroke="{c_hex}" stroke-width="{self.draw_pen_size}" stroke-linecap="round"/>')
                    self.draw_pen_x = new_x
                    self.draw_pen_y = new_y
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_backward":
                    dist = float(passed_args[0]) if passed_args else 0.0
                    rad = math.radians(self.draw_angle)
                    new_x = self.draw_pen_x - dist * math.cos(rad)
                    new_y = self.draw_pen_y - dist * math.sin(rad)
                    if self.draw_pen_down_state:
                        self._draw_line_raster(int(self.draw_pen_x), int(self.draw_pen_y), int(new_x), int(new_y), self.draw_pen_color)
                        c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                        self.draw_svg_elements.append(f'<line x1="{self.draw_pen_x:.1f}" y1="{self.draw_pen_y:.1f}" x2="{new_x:.1f}" y2="{new_y:.1f}" stroke="{c_hex}" stroke-width="{self.draw_pen_size}" stroke-linecap="round"/>')
                    self.draw_pen_x = new_x
                    self.draw_pen_y = new_y
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_left":
                    deg = float(passed_args[0]) if passed_args else 0.0
                    self.draw_angle = (self.draw_angle - deg) % 360.0
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_right":
                    deg = float(passed_args[0]) if passed_args else 0.0
                    self.draw_angle = (self.draw_angle + deg) % 360.0
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_goto":
                    gx = float(passed_args[0]) if passed_args else 0.0
                    gy = float(passed_args[1]) if len(passed_args) > 1 else 0.0
                    if self.draw_pen_down_state:
                        self._draw_line_raster(int(self.draw_pen_x), int(self.draw_pen_y), int(gx), int(gy), self.draw_pen_color)
                        c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                        self.draw_svg_elements.append(f'<line x1="{self.draw_pen_x:.1f}" y1="{self.draw_pen_y:.1f}" x2="{gx:.1f}" y2="{gy:.1f}" stroke="{c_hex}" stroke-width="{self.draw_pen_size}" stroke-linecap="round"/>')
                    self.draw_pen_x = gx
                    self.draw_pen_y = gy
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_get_x":
                    if instr.dest:
                        env[instr.dest] = self.draw_pen_x
                elif callee_name == "draw_get_y":
                    if instr.dest:
                        env[instr.dest] = self.draw_pen_y
                elif callee_name == "draw_get_angle":
                    if instr.dest:
                        env[instr.dest] = self.draw_angle
                elif callee_name == "draw_line":
                    lx1 = int(passed_args[0]) if passed_args else 0
                    ly1 = int(passed_args[1]) if len(passed_args) > 1 else 0
                    lx2 = int(passed_args[2]) if len(passed_args) > 2 else 0
                    ly2 = int(passed_args[3]) if len(passed_args) > 3 else 0
                    self._draw_line_raster(lx1, ly1, lx2, ly2, self.draw_pen_color)
                    c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                    self.draw_svg_elements.append(f'<line x1="{lx1}" y1="{ly1}" x2="{lx2}" y2="{ly2}" stroke="{c_hex}" stroke-width="{self.draw_pen_size}" stroke-linecap="round"/>')
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_rect":
                    rx = int(passed_args[0]) if passed_args else 0
                    ry = int(passed_args[1]) if len(passed_args) > 1 else 0
                    rw = int(passed_args[2]) if len(passed_args) > 2 else 10
                    rh = int(passed_args[3]) if len(passed_args) > 3 else 10
                    fill = int(passed_args[4]) if len(passed_args) > 4 else 0
                    c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                    if fill:
                        for cy in range(max(0, ry), min(self.draw_height, ry + rh)):
                            for cx in range(max(0, rx), min(self.draw_width, rx + rw)):
                                self.draw_pixels[cy][cx] = self.draw_pen_color
                        self.draw_svg_elements.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="{c_hex}"/>')
                    else:
                        self._draw_line_raster(rx, ry, rx + rw, ry, self.draw_pen_color)
                        self._draw_line_raster(rx + rw, ry, rx + rw, ry + rh, self.draw_pen_color)
                        self._draw_line_raster(rx + rw, ry + rh, rx, ry + rh, self.draw_pen_color)
                        self._draw_line_raster(rx, ry + rh, rx, ry, self.draw_pen_color)
                        self.draw_svg_elements.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="none" stroke="{c_hex}" stroke-width="{self.draw_pen_size}"/>')
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_circle":
                    cx = int(passed_args[0]) if passed_args else 0
                    cy = int(passed_args[1]) if len(passed_args) > 1 else 0
                    rad = int(passed_args[2]) if len(passed_args) > 2 else 5
                    fill = int(passed_args[3]) if len(passed_args) > 3 else 0
                    c_hex = f"#{self.draw_pen_color[0]:02x}{self.draw_pen_color[1]:02x}{self.draw_pen_color[2]:02x}"
                    if fill:
                        for y in range(max(0, cy - rad), min(self.draw_height, cy + rad + 1)):
                            for x in range(max(0, cx - rad), min(self.draw_width, cx + rad + 1)):
                                if (x - cx) ** 2 + (y - cy) ** 2 <= rad ** 2:
                                    self.draw_pixels[y][x] = self.draw_pen_color
                        self.draw_svg_elements.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{c_hex}"/>')
                    else:
                        for y in range(max(0, cy - rad), min(self.draw_height, cy + rad + 1)):
                            for x in range(max(0, cx - rad), min(self.draw_width, cx + rad + 1)):
                                d2 = (x - cx) ** 2 + (y - cy) ** 2
                                if abs(d2 - rad ** 2) <= rad * 1.5:
                                    self.draw_pixels[y][x] = self.draw_pen_color
                        self.draw_svg_elements.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="none" stroke="{c_hex}" stroke-width="{self.draw_pen_size}"/>')
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "draw_render_ppm":
                    path = str(passed_args[0]) if passed_args else "output.ppm"
                    try:
                        with open(path, "w", encoding="ascii") as f:
                            f.write(f"P3\n{self.draw_width} {self.draw_height}\n255\n")
                            for row in self.draw_pixels:
                                line_vals = " ".join(f"{r} {g} {b}" for r, g, b in row)
                                f.write(line_vals + "\n")
                        res = 1
                    except Exception:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "draw_render_svg":
                    path = str(passed_args[0]) if passed_args else "output.svg"
                    try:
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.draw_width}" height="{self.draw_height}" viewBox="0 0 {self.draw_width} {self.draw_height}">\n')
                            f.write(f'  <rect width="100%" height="100%" fill="white"/>\n')
                            for el in self.draw_svg_elements:
                                f.write(f"  {el}\n")
                            f.write('</svg>\n')
                        res = 1
                    except Exception:
                        res = 0
                    if instr.dest:
                        env[instr.dest] = res
                # --- 8-Bit Audio & Sound Synthesizer (<sound.gpx>) ---
                elif callee_name == "sound_beep":
                    from compiler import audio
                    freq = int(passed_args[0]) if passed_args else 440
                    dur = int(passed_args[1]) if len(passed_args) > 1 else 200
                    res = 1 if audio.play_beep(freq, dur) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_note_to_freq":
                    from compiler import audio
                    n_str = str(passed_args[0]) if passed_args else ""
                    res = audio.note_to_freq(n_str)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_play_note":
                    from compiler import audio
                    n_str = str(passed_args[0]) if passed_args else "C4"
                    dur = int(passed_args[1]) if len(passed_args) > 1 else 250
                    freq = audio.note_to_freq(n_str)
                    if freq <= 0:
                        time.sleep(max(0, dur) / 1000.0)
                        res = 1
                    else:
                        pcm = audio.generate_pcm(audio.SOUND_WAVE_SQUARE, freq, freq, dur, volume=0.45)
                        res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=False) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_rest":
                    dur = int(passed_args[0]) if passed_args else 100
                    time.sleep(max(0, dur) / 1000.0)
                    if instr.dest:
                        env[instr.dest] = 1
                elif callee_name == "sound_sfx_laser":
                    from compiler import audio
                    pcm = audio.sfx_laser()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_sfx_jump":
                    from compiler import audio
                    pcm = audio.sfx_jump()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_sfx_coin":
                    from compiler import audio
                    pcm = audio.sfx_coin()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_sfx_explosion":
                    from compiler import audio
                    pcm = audio.sfx_explosion()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_sfx_powerup":
                    from compiler import audio
                    pcm = audio.sfx_powerup()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_sfx_gameover":
                    from compiler import audio
                    pcm = audio.sfx_gameover()
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_synth_tone":
                    from compiler import audio
                    wtype = int(passed_args[0]) if passed_args else 0
                    sfreq = float(passed_args[1]) if len(passed_args) > 1 else 440.0
                    efreq = float(passed_args[2]) if len(passed_args) > 2 else sfreq
                    dur = int(passed_args[3]) if len(passed_args) > 3 else 200
                    vol = float(passed_args[4]) if len(passed_args) > 4 else 50.0
                    pcm = audio.generate_pcm(wtype, sfreq, efreq, dur, volume=max(0.0, min(1.0, vol / 100.0)))
                    res = 1 if audio.play_audio(audio.create_wav_file(pcm), async_play=True) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_export_wav":
                    from compiler import audio
                    path = str(passed_args[0]) if passed_args else "sound.wav"
                    wtype = int(passed_args[1]) if len(passed_args) > 1 else 0
                    freq = float(passed_args[2]) if len(passed_args) > 2 else 440.0
                    dur = int(passed_args[3]) if len(passed_args) > 3 else 500
                    pcm = audio.generate_pcm(wtype, freq, freq, dur, volume=0.5)
                    res = 1 if audio.export_wav(path, pcm) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sound_save_sfx_wav":
                    from compiler import audio
                    path = str(passed_args[0]) if passed_args else "sfx.wav"
                    sfx_id = int(passed_args[1]) if len(passed_args) > 1 else 0
                    pcm = audio.get_preset_sfx(sfx_id)
                    res = 1 if audio.export_wav(path, pcm) else 0
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name in ("type", "typeof"):
                    v = passed_args[0] if passed_args else None
                    if isinstance(v, bool):
                        res = "bool"
                    elif isinstance(v, int):
                        res = "int"
                    elif isinstance(v, float):
                        res = "float"
                    elif isinstance(v, str):
                        res = "string"
                    elif isinstance(v, (HeapPointer, Pointer)):
                        res = "pointer"
                    elif isinstance(v, dict):
                        res = "struct"
                    elif isinstance(v, list):
                        res = "array"
                    elif v is None:
                        res = "null"
                    else:
                        res = type(v).__name__
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "time_now_ms":
                    res = int(time.time() * 1000)
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "time_now_sec":
                    res = int(time.time())
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "sleep_ms":
                    ms = int(passed_args[0]) if passed_args else 0
                    if ms > 0:
                        time.sleep(ms / 1000.0)
                    if instr.dest:
                        env[instr.dest] = ms
                elif callee_name == "env_get":
                    k = str(passed_args[0]) if passed_args else ""
                    res = os.environ.get(k, "")
                    if instr.dest:
                        env[instr.dest] = res
                elif callee_name == "env_os_name":
                    os_name = "windows" if sys.platform.startswith("win") else ("darwin" if sys.platform == "darwin" else "linux")
                    if instr.dest:
                        env[instr.dest] = os_name
                elif callee_name == "exit_process":
                    code = int(passed_args[0]) if passed_args else 0
                    return code
                # --- RISC-V Hardware Peripherals & BSP Emulation (<vega/*.gpx>) ---
                elif callee_name == "on_LED":
                    pin = passed_args[0] if passed_args else 31
                    res = self.riscv_sim.hook_on_led(pin) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "off_LED":
                    pin = passed_args[0] if passed_args else 31
                    res = self.riscv_sim.hook_off_led(pin) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name in ("on_LED_RGB", "off_LED_RGB"):
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "GPIO_write_pin":
                    pin = passed_args[0] if passed_args else 0
                    val = passed_args[1] if len(passed_args) > 1 else 0
                    res = self.riscv_sim.hook_gpio_write(pin, val) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "GPIO_read_pin":
                    pin = passed_args[0] if passed_args else 0
                    res = self.riscv_sim.hook_gpio_read(pin) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "read_switch":
                    pin = passed_args[0] if passed_args else 0
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "udelay":
                    us = passed_args[0] if passed_args else 0
                    res = self.riscv_sim.hook_udelay(us) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "delay_ms":
                    ms = passed_args[0] if passed_args else 0
                    res = self.riscv_sim.hook_delay_ms(ms) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "timer_put_delay":
                    timer_no = passed_args[0] if passed_args else 0
                    clocks = passed_args[1] if len(passed_args) > 1 else 0
                    res = self.riscv_sim.hook_timer_delay(timer_no, clocks) if self.riscv_sim else 1
                    if instr.dest: env[instr.dest] = res
                elif callee_name in ("timer_load", "timer_enable", "timer_disable"):
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "uart_init":
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "uart_set_baud_rate":
                    u = passed_args[0] if passed_args else 0
                    b = passed_args[1] if len(passed_args) > 1 else 115200
                    c = passed_args[2] if len(passed_args) > 2 else 100000000
                    res = self.riscv_sim.hook_uart_baud(u, b, c) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "uart_putchar":
                    u = passed_args[0] if passed_args else 0
                    ch = passed_args[1] if len(passed_args) > 1 else ' '
                    res = self.riscv_sim.hook_uart_putchar(u, ch) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name in ("gen_LeftAlign_PWM_Continuous_Mode", "gen_RightAlign_PWM_Continuous_Mode"):
                    ch = passed_args[0] if passed_args else 0
                    p = passed_args[1] if len(passed_args) > 1 else 0
                    d = passed_args[2] if len(passed_args) > 2 else 0
                    res = self.riscv_sim.hook_pwmc_init(ch, p, d) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "PWMC_init":
                    ch = passed_args[0] if passed_args else 0
                    if self.riscv_sim and ch in self.riscv_sim.pwm_channels:
                        self.riscv_sim.pwm_channels[ch]["enabled"] = True
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "PWMC_Set_Period":
                    if self.riscv_sim and len(passed_args) >= 2:
                        ch = passed_args[0]
                        if ch in self.riscv_sim.pwm_channels:
                            self.riscv_sim.pwm_channels[ch]["period"] = passed_args[1]
                            self.riscv_sim.pwm_channels[ch]["enabled"] = True
                            self.riscv_sim.hw_event_log.append(f"[HW:PWMC] Channel {ch} period set: {passed_args[1]}")
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "PWMC_Set_OnOffTime":
                    if self.riscv_sim and len(passed_args) >= 2:
                        ch = passed_args[0]
                        if ch in self.riscv_sim.pwm_channels:
                            self.riscv_sim.pwm_channels[ch]["duty"] = passed_args[1]
                            self.riscv_sim.pwm_channels[ch]["enabled"] = True
                            self.riscv_sim.hw_event_log.append(f"[HW:PWMC] Channel {ch} duty set: {passed_args[1]}")
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "PWMC_Enable":
                    if self.riscv_sim:
                        for ch in self.riscv_sim.pwm_channels:
                            if self.riscv_sim.pwm_channels[ch]["period"] > 0:
                                self.riscv_sim.pwm_channels[ch]["enabled"] = True
                        self.riscv_sim.hw_event_log.append("[HW:PWMC] PWM output enabled")
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "PWMC_Disable":
                    if self.riscv_sim:
                        for ch in self.riscv_sim.pwm_channels:
                            self.riscv_sim.pwm_channels[ch]["enabled"] = False
                        self.riscv_sim.hw_event_log.append("[HW:PWMC] PWM output disabled")
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "i2c_initialize":
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "i2c_start":
                    i2c_no = passed_args[0] if passed_args else 0
                    is_r = passed_args[2] if len(passed_args) > 2 else 0
                    res = self.riscv_sim.hook_i2c_start(i2c_no, is_r) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "i2c_stop":
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "SPI_init":
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "SPI_transmit":
                    spi_no = passed_args[0] if passed_args else 0
                    data = passed_args[1] if len(passed_args) > 1 else 0
                    res = self.riscv_sim.hook_spi_transmit(spi_no, data) if self.riscv_sim else 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name == "SPI_wait_if_busy":
                    res = 0
                    if instr.dest: env[instr.dest] = res
                elif callee_name in ("enable_irq", "interrupt_enable", "disable_sw_irq", "enable_sw_irq", "generate_sw_irq", "sw_irq_register_handler", "irq_register_handler"):
                    res = 0
                    if instr.dest: env[instr.dest] = res
                else:
                    if callee_name not in self.functions:
                        raise VMError(f"Function '{callee_name}' not defined in VM")
                    ret_val = self.execute_function(self.functions[callee_name], passed_args)
                    if instr.dest:
                        env[instr.dest] = ret_val

                pc += 1

            elif isinstance(instr, ReturnIR):
                if func.name in ("main",) or func.name.startswith("gpx_anon_"):
                    for k, v in env.items():
                        if not k.startswith("t") or not k[1:].isdigit():
                            self.globals[k] = v
                if instr.value:
                    ret_val = env.get(instr.value)
                    if self.riscv_sim:
                        self.riscv_sim.sync_from_vm_env(env, ret_val)
                    return ret_val
                if self.riscv_sim:
                    self.riscv_sim.sync_from_vm_env(env, None)
                return None

            else:
                raise VMError(f"Unknown instruction in VM: {instr}")

        if func.name in ("main",) or func.name.startswith("gpx_anon_"):
            for k, v in env.items():
                if not k.startswith("t") or not k[1:].isdigit():
                    self.globals[k] = v
        if self.riscv_sim:
            self.riscv_sim.sync_from_vm_env(env, None)
        return None

    @staticmethod
    def _format_printf(fmt: str, args: List[Any]) -> str:
        res: List[str] = []
        arg_idx = 0
        i = 0
        n = len(fmt)
        while i < n:
            if fmt[i] != '%':
                res.append(fmt[i])
                i += 1
                continue

            i += 1  # Skip '%'
            if i >= n:
                res.append('%')
                break
            if fmt[i] == '%':
                res.append('%')
                i += 1
                continue

            # Parse flags, width, precision
            flags = ""
            while i < n and fmt[i] in "-+ 0#":
                flags += fmt[i]
                i += 1

            width = ""
            while i < n and fmt[i].isdigit():
                width += fmt[i]
                i += 1

            prec = ""
            if i < n and fmt[i] == '.':
                i += 1
                while i < n and fmt[i].isdigit():
                    prec += fmt[i]
                    i += 1

            # Length modifiers (e.g. l, ll, h)
            while i < n and fmt[i] in "lhjztL":
                i += 1

            if i >= n:
                break

            conv = fmt[i]
            i += 1

            val = args[arg_idx] if arg_idx < len(args) else None
            arg_idx += 1

            spec_fmt = "%" + flags + width + (("." + prec) if prec != "" else "")

            if conv == 'b':
                b_str = "true" if bool(val) else "false"
                if width:
                    w = int(width)
                    if '-' in flags:
                        b_str = b_str.ljust(w)
                    else:
                        b_str = b_str.rjust(w)
                res.append(b_str)
            elif conv in ('d', 'i'):
                int_val = int(val) if val is not None else 0
                res.append((spec_fmt + "d") % int_val)
            elif conv == 'u':
                int_val = int(val) if val is not None else 0
                if int_val < 0:
                    int_val = (1 << 64) + int_val
                res.append((spec_fmt + "d") % int_val)
            elif conv in ('f', 'F'):
                flt_val = float(val) if val is not None else 0.0
                p = f".{prec}" if prec != "" else ".6"
                full_spec = "%" + flags + width + p + "f"
                res.append(full_spec % flt_val)
            elif conv in ('e', 'E'):
                flt_val = float(val) if val is not None else 0.0
                p = f".{prec}" if prec != "" else ".6"
                full_spec = "%" + flags + width + p + conv
                res.append(full_spec % flt_val)
            elif conv in ('g', 'G'):
                flt_val = float(val) if val is not None else 0.0
                p = f".{prec}" if prec != "" else ""
                full_spec = "%" + flags + width + p + conv
                res.append(full_spec % flt_val)
            elif conv == 'c':
                if isinstance(val, str) and len(val) > 0:
                    c_val = val[0]
                elif isinstance(val, int):
                    c_val = chr(val)
                else:
                    c_val = str(val)[0] if val else ' '
                res.append(c_val)
            elif conv == 's':
                s_val = str(val) if val is not None else "(null)"
                res.append((spec_fmt + "s") % s_val)
            elif conv in ('x', 'X'):
                int_val = int(val) if val is not None else 0
                if int_val < 0:
                    int_val = (1 << 64) + int_val
                res.append((spec_fmt + conv) % int_val)
            elif conv == 'o':
                int_val = int(val) if val is not None else 0
                if int_val < 0:
                    int_val = (1 << 64) + int_val
                res.append((spec_fmt + "o") % int_val)
            elif conv == 'p':
                if val is None or val == 0:
                    res.append("(nil)")
                else:
                    res.append(f"0x{id(val):x}")
            else:
                res.append(f"%{conv}")

        return "".join(res)

    def _draw_line_raster(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        """Bresenham's line algorithm for 2D software canvas rasterization."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        while True:
            for py in range(max(0, y0 - self.draw_pen_size // 2), min(self.draw_height, y0 + (self.draw_pen_size + 1) // 2)):
                for px in range(max(0, x0 - self.draw_pen_size // 2), min(self.draw_width, x0 + (self.draw_pen_size + 1) // 2)):
                    self.draw_pixels[py][px] = color

            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

