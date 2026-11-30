"""
Target-Independent Intermediate Representation (IR) Optimizer for GPX.
Performs:
- Constant folding (e.g., 2 + 3 -> 5)
- Constant propagation (propagating known values across instructions)
- Algebraic simplifications (x + 0 -> x, x * 1 -> x, x * 0 -> 0)
- Dead code elimination (removing unused temporary assignments)
- Unreachable code elimination (pruning code after unconditional jumps or returns)
"""

from typing import List, Dict, Set, Any, Optional
from compiler.ir import (
    IRModule, IRFunction, IRInstruction,
    Label, LoadConst, Copy, BinOpIR, UnaryOpIR,
    Jump, JumpIfFalse, JumpIfTrue, ParamIR, CallIR, ReturnIR,
    GetFieldIR, SetFieldIR, InitStructIR,
    AddrOfIR, DerefIR, StoreDerefIR, IndirectGetFieldIR, IndirectSetFieldIR,
    InitArrayIR, GetIndexIR, SetIndexIR, AddrOfIndexIR, CastIR
)


class IROptimizer:
    def __init__(self, max_iterations: int = 5):
        self.max_iterations = max_iterations

    def optimize(self, module: IRModule) -> IRModule:
        optimized_functions = []
        for func in module.functions:
            optimized_func = self.optimize_function(func)
            optimized_functions.append(optimized_func)
        return IRModule(functions=optimized_functions, structs=module.structs, unions=module.unions, enums=getattr(module, "enums", None))

    def optimize_function(self, func: IRFunction) -> IRFunction:
        instructions = list(func.instructions)

        for _ in range(self.max_iterations):
            prev_len = len(instructions)
            instructions = self.constant_folding_pass(instructions)
            instructions = self.unreachable_code_pass(instructions)
            instructions = self.dead_code_elimination_pass(instructions, func.params)
            if len(instructions) == prev_len:
                break

        return IRFunction(
            name=func.name,
            params=func.params,
            instructions=instructions,
            param_types=getattr(func, "param_types", None),
            return_type=getattr(func, "return_type", None),
            var_types=getattr(func, "var_types", None)
        )

    # -----------------------------------------------------
    # 1. Constant Folding & Algebraic Simplifications
    # -----------------------------------------------------

    def constant_folding_pass(self, instructions: List[IRInstruction]) -> List[IRInstruction]:
        new_insts: List[IRInstruction] = []
        # Variables whose address is taken can be mutated through pointers and calls
        escaped_vars: Set[str] = {
            instr.src for instr in instructions if isinstance(instr, AddrOfIR)
        } | {
            instr.array for instr in instructions if isinstance(instr, AddrOfIndexIR)
        }
        # Constants map: temp/var -> literal value
        const_map: Dict[str, Any] = {}

        for instr in instructions:
            # Labels, Jumps, Calls, and pointer/array stores invalidate local constant propagation
            if isinstance(instr, (Label, Jump, JumpIfFalse, JumpIfTrue, CallIR, StoreDerefIR, IndirectSetFieldIR, SetIndexIR)):
                const_map.clear()
                new_insts.append(instr)
                continue

            if isinstance(instr, LoadConst):
                if instr.dest not in escaped_vars:
                    const_map[instr.dest] = instr.value
                new_insts.append(instr)

            elif isinstance(instr, Copy):
                if instr.src in const_map and instr.dest not in escaped_vars:
                    val = const_map[instr.src]
                    const_map[instr.dest] = val
                    new_insts.append(LoadConst(dest=instr.dest, value=val))
                else:
                    const_map.pop(instr.dest, None)
                    new_insts.append(instr)

            elif isinstance(instr, UnaryOpIR):
                src_val = const_map.get(instr.src)
                if src_val is not None:
                    folded_val = None
                    if instr.op == "-":
                        folded_val = -src_val
                    elif instr.op == "!":
                        folded_val = not src_val
                    elif instr.op == "~" and isinstance(src_val, int):
                        folded_val = ~src_val

                    if folded_val is not None:
                        const_map[instr.dest] = folded_val
                        new_insts.append(LoadConst(dest=instr.dest, value=folded_val))
                        continue
                const_map.pop(instr.dest, None)
                new_insts.append(instr)

            elif isinstance(instr, BinOpIR):
                left_val = const_map.get(instr.left)
                right_val = const_map.get(instr.right)

                # Pure Constant Folding
                if left_val is not None and right_val is not None:
                    folded = self._eval_binop(left_val, instr.op, right_val)
                    if folded is not None:
                        const_map[instr.dest] = folded
                        new_insts.append(LoadConst(dest=instr.dest, value=folded))
                        continue

                # Algebraic Simplifications with one constant
                simplified = self._simplify_algebraic(instr, left_val, right_val)
                if simplified is not None:
                    new_insts.append(simplified)
                    continue

                const_map.pop(instr.dest, None)
                new_insts.append(instr)

            elif isinstance(instr, (ParamIR, ReturnIR)):
                new_insts.append(instr)

            else:
                new_insts.append(instr)

        return new_insts

    def _eval_binop(self, left: Any, op: str, right: Any) -> Optional[Any]:
        try:
            if op == "+":
                return left + right
            elif op == "-":
                return left - right
            elif op == "*":
                return left * right
            elif op == "/" and right != 0:
                return left / right if (isinstance(left, float) or isinstance(right, float)) else left // right
            elif op == "%" and right != 0:
                return left % right
            elif op == "==":
                return left == right
            elif op == "!=":
                return left != right
            elif op == "<":
                return left < right
            elif op == "<=":
                return left <= right
            elif op == ">":
                return left > right
            elif op == ">=":
                return left >= right
            elif op == "&&":
                return bool(left) and bool(right)
            elif op == "||":
                return bool(left) or bool(right)
            elif op == "&" and isinstance(left, int) and isinstance(right, int):
                return left & right
            elif op == "|" and isinstance(left, int) and isinstance(right, int):
                return left | right
            elif op == "^" and isinstance(left, int) and isinstance(right, int):
                return left ^ right
            elif op == "<<" and isinstance(left, int) and isinstance(right, int):
                return left << right
            elif op == ">>" and isinstance(left, int) and isinstance(right, int):
                return left >> right
        except Exception:
            return None
        return None

    def _simplify_algebraic(self, instr: BinOpIR, left_val: Optional[Any], right_val: Optional[Any]) -> Optional[IRInstruction]:
        op = instr.op
        # x + 0 -> x
        if op == "+" and right_val == 0:
            return Copy(dest=instr.dest, src=instr.left)
        if op == "+" and left_val == 0:
            return Copy(dest=instr.dest, src=instr.right)

        # x - 0 -> x
        if op == "-" and right_val == 0:
            return Copy(dest=instr.dest, src=instr.left)

        # x * 1 -> x
        if op == "*" and right_val == 1:
            return Copy(dest=instr.dest, src=instr.left)
        if op == "*" and left_val == 1:
            return Copy(dest=instr.dest, src=instr.right)

        # x * 0 -> 0
        if op == "*" and (left_val == 0 or right_val == 0):
            return LoadConst(dest=instr.dest, value=0)

        return None

    # -----------------------------------------------------
    # 2. Unreachable Code Elimination
    # -----------------------------------------------------

    def unreachable_code_pass(self, instructions: List[IRInstruction]) -> List[IRInstruction]:
        new_insts: List[IRInstruction] = []
        is_reachable = True

        for instr in instructions:
            if isinstance(instr, Label):
                is_reachable = True

            if is_reachable:
                new_insts.append(instr)

            # Unconditional jumps or return make the subsequent code unreachable until the next label
            if isinstance(instr, (Jump, ReturnIR)):
                is_reachable = False

        return new_insts

    # -----------------------------------------------------
    # 3. Dead Code Elimination (Temporaries only)
    # -----------------------------------------------------

    def dead_code_elimination_pass(self, instructions: List[IRInstruction], params: List[str]) -> List[IRInstruction]:
        # Count how many times each register/temporary is READ
        used_registers: Set[str] = set()

        for instr in instructions:
            if isinstance(instr, Copy):
                used_registers.add(instr.src)
            elif isinstance(instr, BinOpIR):
                used_registers.add(instr.left)
                used_registers.add(instr.right)
            elif isinstance(instr, UnaryOpIR):
                used_registers.add(instr.src)
            elif isinstance(instr, (JumpIfFalse, JumpIfTrue)):
                used_registers.add(instr.condition)
            elif isinstance(instr, ParamIR):
                used_registers.add(instr.arg)
            elif isinstance(instr, ReturnIR) and instr.value:
                used_registers.add(instr.value)
            elif isinstance(instr, GetFieldIR):
                used_registers.add(instr.object)
            elif isinstance(instr, SetFieldIR):
                used_registers.add(instr.object)
                used_registers.add(instr.src)
            elif isinstance(instr, AddrOfIR):
                used_registers.add(instr.src)
            elif isinstance(instr, DerefIR):
                used_registers.add(instr.ptr)
            elif isinstance(instr, StoreDerefIR):
                used_registers.add(instr.ptr)
                used_registers.add(instr.src)
            elif isinstance(instr, IndirectGetFieldIR):
                used_registers.add(instr.ptr)
            elif isinstance(instr, IndirectSetFieldIR):
                used_registers.add(instr.ptr)
                used_registers.add(instr.src)
            elif isinstance(instr, GetIndexIR):
                used_registers.add(instr.array)
                used_registers.add(instr.index)
            elif isinstance(instr, SetIndexIR):
                used_registers.add(instr.array)
                used_registers.add(instr.index)
                used_registers.add(instr.src)
            elif isinstance(instr, AddrOfIndexIR):
                used_registers.add(instr.array)
                used_registers.add(instr.index)
            elif isinstance(instr, CastIR):
                used_registers.add(instr.src)

        # Filter out instructions assigning to an unused temporary `t<num>`
        new_insts: List[IRInstruction] = []
        for instr in instructions:
            if isinstance(instr, CallIR):
                # Function calls can have side effects and must never be eliminated
                new_insts.append(instr)
                continue
            dest = getattr(instr, "dest", None)
            # Only eliminate compiler-generated temporaries (t0, t1, ...)
            # Keep named user variables intact
            if dest and dest.startswith("t") and dest[1:].isdigit():
                if dest not in used_registers:
                    # Skip dead temporary instruction
                    continue
            new_insts.append(instr)

        return new_insts
