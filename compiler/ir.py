"""
Target-Agnostic Three-Address Code (TAC) Intermediate Representation (IR)
and AST Lowering for the GPX programming language.
"""

from dataclasses import dataclass
from typing import List, Optional, Any, Dict
from compiler.ast_nodes import (
    Program, ASTNode, VarDecl, FunctionDecl, Block,
    IfStmt, WhileStmt, DoWhileStmt, ForStmt, ForEachStmt, RepeatStmt,
    ReturnStmt, AssignStmt, MemberAssignStmt, ExprStmt,
    BinaryOp, UnaryOp, IntegerLiteral, FloatLiteral, CharLiteral,
    BooleanLiteral, StringLiteral, IdentifierExpr, CallExpr, Expr,
    StructDecl, UnionDecl, MemberAccessExpr, StructInitExpr,
    InterfaceDecl,
    NullLiteral, AddressOfExpr, DerefExpr, IndirectMemberAccessExpr,
    DerefAssignStmt, IndirectMemberAssignStmt,
    IndexExpr, ArrayLiteralExpr, ArrayRepeatInitExpr, IndexAssignStmt,
    SizeofExpr, CastExpr, BreakStmt, ContinueStmt,
    ConstDecl, EnumVariant, EnumDecl, CaseClause, SwitchStmt, ScopeAccessExpr,
    MethodCallExpr
)


# ---------------------------------------------------------
# IR Instructions
# ---------------------------------------------------------

@dataclass
class IRInstruction:
    """Base class for all TAC instructions."""
    pass


@dataclass
class Label(IRInstruction):
    name: str

    def __repr__(self) -> str:
        return f"{self.name}:"


@dataclass
class LoadConst(IRInstruction):
    dest: str
    value: Any  # int, bool, str, float
    is_char: bool = False

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.value!r}"


@dataclass
class Copy(IRInstruction):
    dest: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.src}"


@dataclass
class BinOpIR(IRInstruction):
    dest: str
    left: str
    op: str
    right: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.left} {self.op} {self.right}"


@dataclass
class UnaryOpIR(IRInstruction):
    dest: str
    op: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.op}{self.src}"


@dataclass
class Jump(IRInstruction):
    target: str

    def __repr__(self) -> str:
        return f"    jump {self.target}"


@dataclass
class JumpIfFalse(IRInstruction):
    condition: str
    target: str

    def __repr__(self) -> str:
        return f"    jump_if_false {self.condition}, {self.target}"


@dataclass
class JumpIfTrue(IRInstruction):
    condition: str
    target: str

    def __repr__(self) -> str:
        return f"    jump_if_true {self.condition}, {self.target}"


@dataclass
class ParamIR(IRInstruction):
    arg: str

    def __repr__(self) -> str:
        return f"    param {self.arg}"


@dataclass
class CallIR(IRInstruction):
    dest: Optional[str]
    callee: str
    num_args: int

    def __repr__(self) -> str:
        if self.dest:
            return f"    {self.dest} = call {self.callee}, {self.num_args}"
        return f"    call {self.callee}, {self.num_args}"


@dataclass
class ReturnIR(IRInstruction):
    value: Optional[str]

    def __repr__(self) -> str:
        if self.value:
            return f"    return {self.value}"
        return "    return"


@dataclass
class GetFieldIR(IRInstruction):
    dest: str
    object: str
    field: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.object}.{self.field}"


@dataclass
class SetFieldIR(IRInstruction):
    object: str
    field: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.object}.{self.field} = {self.src}"


@dataclass
class InitStructIR(IRInstruction):
    dest: str
    struct_name: str

    def __repr__(self) -> str:
        return f"    {self.dest} = init_struct {self.struct_name}"


@dataclass
class AddrOfIR(IRInstruction):
    dest: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.dest} = &{self.src}"


@dataclass
class DerefIR(IRInstruction):
    dest: str
    ptr: str

    def __repr__(self) -> str:
        return f"    {self.dest} = *{self.ptr}"


@dataclass
class StoreDerefIR(IRInstruction):
    ptr: str
    src: str

    def __repr__(self) -> str:
        return f"    *{self.ptr} = {self.src}"


@dataclass
class IndirectGetFieldIR(IRInstruction):
    dest: str
    ptr: str
    field: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.ptr}->{self.field}"


@dataclass
class IndirectSetFieldIR(IRInstruction):
    ptr: str
    field: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.ptr}->{self.field} = {self.src}"


@dataclass
class InitArrayIR(IRInstruction):
    dest: str
    elem_type: str
    size: int

    def __repr__(self) -> str:
        return f"    {self.dest} = init_array {self.elem_type}, {self.size}"


@dataclass
class GetIndexIR(IRInstruction):
    dest: str
    array: str
    index: str

    def __repr__(self) -> str:
        return f"    {self.dest} = {self.array}[{self.index}]"


@dataclass
class SetIndexIR(IRInstruction):
    array: str
    index: str
    src: str

    def __repr__(self) -> str:
        return f"    {self.array}[{self.index}] = {self.src}"


@dataclass
class AddrOfIndexIR(IRInstruction):
    dest: str
    array: str
    index: str

    def __repr__(self) -> str:
        return f"    {self.dest} = &{self.array}[{self.index}]"


@dataclass
class CastIR(IRInstruction):
    dest: str
    src: str
    target_type: str

    def __repr__(self) -> str:
        return f"    {self.dest} = cast {self.src} as {self.target_type}"


# ---------------------------------------------------------
# IR Containers
# ---------------------------------------------------------

@dataclass
class IRFunction:
    name: str
    params: List[str]
    instructions: List[IRInstruction]
    param_types: Optional[List[str]] = None
    return_type: Optional[str] = None
    var_types: Optional[Dict[str, str]] = None

    def __repr__(self) -> str:
        params_str = ", ".join(self.params)
        body_str = "\n".join(repr(i) for i in self.instructions)
        return f"function {self.name}({params_str}):\n{body_str}"


@dataclass
class IRModule:
    functions: List[IRFunction]
    structs: List[StructDecl] = None
    unions: List[UnionDecl] = None
    enums: List[EnumDecl] = None

    def __init__(self, functions: Optional[List[IRFunction]] = None, structs: Optional[List[StructDecl]] = None, unions: Optional[List[UnionDecl]] = None, enums: Optional[List[EnumDecl]] = None):
        self.functions = functions or []
        self.structs = structs or []
        self.unions = unions or []
        self.enums = enums or []

    def __repr__(self) -> str:
        return "\n\n".join(repr(fn) for fn in self.functions)


# ---------------------------------------------------------
# AST -> IR Lowering Generator
# ---------------------------------------------------------

class IRGenerator:
    def __init__(self):
        self.temp_counter = 0
        self.label_counter = 0
        self.functions: List[IRFunction] = []
        self.structs: List[StructDecl] = []
        self.unions: List[UnionDecl] = []
        self.enums: List[EnumDecl] = []
        self.enum_variants: Dict[str, int] = {}
        self.constants: Dict[str, Any] = {}
        self.current_instructions: List[IRInstruction] = []
        self.current_var_types: Dict[str, str] = {}
        self.current_param_names: List[str] = []
        self.loop_stack: List[tuple[Optional[str], str]] = []

    def eval_const_expr(self, expr: Expr) -> Optional[Any]:
        if isinstance(expr, (IntegerLiteral, FloatLiteral, CharLiteral, BooleanLiteral, StringLiteral)):
            return expr.value
        elif isinstance(expr, IdentifierExpr):
            if expr.name in self.constants:
                return self.constants[expr.name]
            if expr.name in self.enum_variants:
                return self.enum_variants[expr.name]
        elif isinstance(expr, ScopeAccessExpr):
            key = f"{expr.scope}::{expr.member}"
            return self.enum_variants.get(key, self.enum_variants.get(expr.member))
        elif isinstance(expr, UnaryOp):
            val = self.eval_const_expr(expr.operand)
            if val is not None:
                if expr.operator == "-":
                    return -val
                elif expr.operator == "!":
                    return not val
                elif expr.operator == "~" and isinstance(val, int):
                    return ~val
        elif isinstance(expr, BinaryOp):
            l = self.eval_const_expr(expr.left)
            r = self.eval_const_expr(expr.right)
            if l is not None and r is not None:
                op = expr.operator
                if op == "+": return l + r
                elif op == "-": return l - r
                elif op == "*": return l * r
                elif op == "/" and r != 0: return l / r if (isinstance(l, float) or isinstance(r, float)) else l // r
                elif op == "%" and r != 0: return l % r
                elif op == "&" and isinstance(l, int) and isinstance(r, int): return l & r
                elif op == "|" and isinstance(l, int) and isinstance(r, int): return l | r
                elif op == "^" and isinstance(l, int) and isinstance(r, int): return l ^ r
                elif op == "<<" and isinstance(l, int) and isinstance(r, int): return l << r
                elif op == ">>" and isinstance(l, int) and isinstance(r, int): return l >> r
        return None

    def register_enum(self, enum_decl: EnumDecl) -> None:
        self.enums.append(enum_decl)
        curr_val = 0
        for variant in enum_decl.variants:
            if variant.value is not None:
                v_val = self.eval_const_expr(variant.value)
                if v_val is not None and isinstance(v_val, int):
                    curr_val = v_val
            self.enum_variants[f"{enum_decl.name}::{variant.name}"] = curr_val
            self.enum_variants[variant.name] = curr_val
            curr_val += 1

    def register_const(self, const_decl: ConstDecl) -> None:
        val = self.eval_const_expr(const_decl.initializer)
        if val is not None:
            self.constants[const_decl.name] = val

    def new_temp(self) -> str:
        t = f"t{self.temp_counter}"
        self.temp_counter += 1
        return t

    def new_label(self, prefix: str = "L") -> str:
        lbl = f"{prefix}_{self.label_counter}"
        self.label_counter += 1
        return lbl

    def emit(self, instruction: IRInstruction) -> None:
        self.current_instructions.append(instruction)

    def generate(self, program: Program) -> IRModule:
        top_level_stmts = []

        for decl in program.declarations:
            if isinstance(decl, InterfaceDecl):
                pass
            elif isinstance(decl, StructDecl):
                self.structs.append(decl)
            elif isinstance(decl, UnionDecl):
                self.unions.append(decl)
            elif isinstance(decl, EnumDecl):
                self.register_enum(decl)
            elif isinstance(decl, ConstDecl):
                self.register_const(decl)
                top_level_stmts.append(decl)
            elif isinstance(decl, FunctionDecl):
                if decl.body is not None:
                    self.lower_function(decl)
            else:
                top_level_stmts.append(decl)

        # If there are top-level script statements, wrap them into a synthetic 'main' function
        # if 'main' isn't already declared
        has_main = any(f.name == "main" for f in self.functions)
        if top_level_stmts:
            if not has_main:
                self.current_instructions = []
                self.current_var_types = {}
                self.current_param_names = []
                for stmt in top_level_stmts:
                    self.lower_stmt(stmt)
                # Default return 0 if no explicit return
                self.emit(ReturnIR(value=None))
                self.functions.append(IRFunction(name="main", params=[], instructions=self.current_instructions, var_types=dict(self.current_var_types)))
            else:
                # Prepend top-level statements to main
                main_fn = next(f for f in self.functions if f.name == "main")
                self.current_instructions = []
                self.current_var_types = {}
                self.current_param_names = []
                for stmt in top_level_stmts:
                    self.lower_stmt(stmt)
                main_fn.instructions = self.current_instructions + main_fn.instructions
                if main_fn.var_types is None:
                    main_fn.var_types = {}
                main_fn.var_types.update(self.current_var_types)

        return IRModule(functions=self.functions, structs=self.structs, unions=self.unions, enums=self.enums)

    def lower_function(self, func: FunctionDecl) -> None:
        self.current_instructions = []
        self.current_var_types = {}
        param_names = [p.name for p in func.params]
        self.current_param_names = param_names
        for p in func.params:
            if p.type_name:
                self.current_var_types[p.name] = p.type_name

        for stmt in func.body.statements:
            self.lower_stmt(stmt)

        # Ensure every function ends with a return instruction
        if not self.current_instructions or not isinstance(self.current_instructions[-1], ReturnIR):
            self.emit(ReturnIR(value=None))

        param_types = [p.type_name for p in func.params]
        self.functions.append(
            IRFunction(
                name=func.name,
                params=param_names,
                instructions=self.current_instructions,
                param_types=param_types,
                return_type=func.return_type,
                var_types=dict(self.current_var_types)
            )
        )

    def lower_stmt(self, stmt: ASTNode) -> None:
        if isinstance(stmt, VarDecl):
            if stmt.type_annotation:
                self.current_var_types[stmt.name] = stmt.type_annotation
            if stmt.type_annotation and stmt.type_annotation.startswith("[") and stmt.type_annotation.endswith("]"):
                inner = stmt.type_annotation[1:-1].strip()
                elem_part, size_part = inner.split(";", 1)
                elem_type = elem_part.strip()
                size = int(size_part.strip())
                self.emit(InitArrayIR(dest=stmt.name, elem_type=elem_type, size=size))
                if isinstance(stmt.initializer, ArrayLiteralExpr):
                    for i, el in enumerate(stmt.initializer.elements):
                        val_temp = self.lower_expr(el)
                        idx_temp = self.new_temp()
                        self.emit(LoadConst(dest=idx_temp, value=i))
                        self.emit(SetIndexIR(array=stmt.name, index=idx_temp, src=val_temp))
                elif isinstance(stmt.initializer, ArrayRepeatInitExpr):
                    count = stmt.initializer.count.value if isinstance(stmt.initializer.count, IntegerLiteral) else size
                    val_temp = self.lower_expr(stmt.initializer.value)
                    for i in range(count):
                        idx_temp = self.new_temp()
                        self.emit(LoadConst(dest=idx_temp, value=i))
                        self.emit(SetIndexIR(array=stmt.name, index=idx_temp, src=val_temp))
                elif stmt.initializer:
                    val_temp = self.lower_expr(stmt.initializer)
                    self.emit(Copy(dest=stmt.name, src=val_temp))
            elif stmt.initializer:
                val_temp = self.lower_expr(stmt.initializer)
                self.emit(Copy(dest=stmt.name, src=val_temp))
            elif stmt.type_annotation:
                if any(s.name == stmt.type_annotation for s in self.structs) or any(u.name == stmt.type_annotation for u in self.unions):
                    self.emit(InitStructIR(dest=stmt.name, struct_name=stmt.type_annotation))
        elif isinstance(stmt, AssignStmt):
            val_temp = self.lower_expr(stmt.value)
            self.emit(Copy(dest=stmt.name, src=val_temp))
        elif isinstance(stmt, IndexAssignStmt):
            arr_temp = self.lower_expr(stmt.array)
            idx_temp = self.lower_expr(stmt.index)
            val_temp = self.lower_expr(stmt.value)
            self.emit(SetIndexIR(array=arr_temp, index=idx_temp, src=val_temp))
        elif isinstance(stmt, MemberAssignStmt):
            val_temp = self.lower_expr(stmt.value)
            obj_type = self.current_var_types.get(stmt.object_name, "")
            if obj_type.startswith("*"):
                self.emit(IndirectSetFieldIR(ptr=stmt.object_name, field=stmt.member, src=val_temp))
            else:
                self.emit(SetFieldIR(object=stmt.object_name, field=stmt.member, src=val_temp))
        elif isinstance(stmt, DerefAssignStmt):
            ptr_temp = self.lower_expr(stmt.pointer)
            val_temp = self.lower_expr(stmt.value)
            self.emit(StoreDerefIR(ptr=ptr_temp, src=val_temp))
        elif isinstance(stmt, IndirectMemberAssignStmt):
            val_temp = self.lower_expr(stmt.value)
            self.emit(IndirectSetFieldIR(ptr=stmt.object_name, field=stmt.member, src=val_temp))
        elif isinstance(stmt, ConstDecl):
            self.register_const(stmt)
            if stmt.type_name:
                self.current_var_types[stmt.name] = stmt.type_name
            val_temp = self.lower_expr(stmt.initializer)
            self.emit(Copy(dest=stmt.name, src=val_temp))
        elif isinstance(stmt, EnumDecl):
            self.register_enum(stmt)
        elif isinstance(stmt, SwitchStmt):
            self.lower_switch(stmt)
        elif isinstance(stmt, ReturnStmt):
            val_temp = self.lower_expr(stmt.value) if stmt.value else None
            self.emit(ReturnIR(value=val_temp))
        elif isinstance(stmt, BreakStmt):
            if not self.loop_stack:
                raise RuntimeError("break outside of loop or switch")
            _, break_label = self.loop_stack[-1]
            if not break_label:
                raise RuntimeError("break outside of loop or switch")
            self.emit(Jump(target=break_label))
        elif isinstance(stmt, ContinueStmt):
            if not self.loop_stack:
                raise RuntimeError("continue outside of loop")
            continue_label, _ = self.loop_stack[-1]
            if not continue_label:
                raise RuntimeError("continue outside of loop")
            self.emit(Jump(target=continue_label))
        elif isinstance(stmt, ExprStmt):
            self.lower_expr(stmt.expr)
        elif isinstance(stmt, Block):
            for s in stmt.statements:
                self.lower_stmt(s)
        elif isinstance(stmt, IfStmt):
            self.lower_if(stmt)
        elif isinstance(stmt, WhileStmt):
            self.lower_while(stmt)
        elif isinstance(stmt, DoWhileStmt):
            self.lower_dowhile(stmt)
        elif isinstance(stmt, ForStmt):
            self.lower_for(stmt)
        elif isinstance(stmt, ForEachStmt):
            self.lower_foreach(stmt)
        elif isinstance(stmt, RepeatStmt):
            self.lower_repeat(stmt)
        elif isinstance(stmt, (StructDecl, UnionDecl)):
            pass
        else:
            raise NotImplementedError(f"Cannot lower statement: {stmt}")

    def lower_if(self, stmt: IfStmt) -> None:
        cond_temp = self.lower_expr(stmt.condition)
        label_else = self.new_label("else")
        label_end = self.new_label("end_if")

        self.emit(JumpIfFalse(condition=cond_temp, target=label_else if stmt.else_branch else label_end))

        # Then block
        self.lower_stmt(stmt.then_branch)

        if stmt.else_branch:
            self.emit(Jump(target=label_end))
            self.emit(Label(name=label_else))
            self.lower_stmt(stmt.else_branch)

        self.emit(Label(name=label_end))

    def lower_while(self, stmt: WhileStmt) -> None:
        label_start = self.new_label("while_start")
        label_end = self.new_label("while_end")

        self.emit(Label(name=label_start))
        cond_temp = self.lower_expr(stmt.condition)
        self.emit(JumpIfFalse(condition=cond_temp, target=label_end))

        # Body
        self.loop_stack.append((label_start, label_end))
        try:
            self.lower_stmt(stmt.body)
        finally:
            self.loop_stack.pop()

        self.emit(Jump(target=label_start))
        self.emit(Label(name=label_end))

    def lower_dowhile(self, stmt: DoWhileStmt) -> None:
        label_start = self.new_label("dowhile_start")
        label_cond = self.new_label("dowhile_cond")
        label_end = self.new_label("dowhile_end")

        self.emit(Label(name=label_start))
        self.loop_stack.append((label_cond, label_end))
        try:
            self.lower_stmt(stmt.body)
        finally:
            self.loop_stack.pop()

        self.emit(Label(name=label_cond))
        cond_temp = self.lower_expr(stmt.condition)
        self.emit(JumpIfFalse(condition=cond_temp, target=label_end))
        self.emit(Jump(target=label_start))
        self.emit(Label(name=label_end))

    def lower_for(self, stmt: ForStmt) -> None:
        if stmt.init:
            self.lower_stmt(stmt.init)

        label_start = self.new_label("for_start")
        label_step = self.new_label("for_step")
        label_end = self.new_label("for_end")

        self.emit(Label(name=label_start))
        if stmt.condition:
            cond_temp = self.lower_expr(stmt.condition)
            self.emit(JumpIfFalse(condition=cond_temp, target=label_end))

        self.loop_stack.append((label_step, label_end))
        try:
            self.lower_stmt(stmt.body)
        finally:
            self.loop_stack.pop()

        self.emit(Label(name=label_step))
        if stmt.update:
            self.lower_stmt(stmt.update)

        self.emit(Jump(target=label_start))
        self.emit(Label(name=label_end))

    def lower_foreach(self, stmt: ForEachStmt) -> None:
        start_temp = self.lower_expr(stmt.start)
        end_temp = self.lower_expr(stmt.end)
        self.emit(Copy(dest=stmt.item_name, src=start_temp))

        label_start = self.new_label("foreach_start")
        label_step = self.new_label("foreach_step")
        label_end = self.new_label("foreach_end")

        self.emit(Label(name=label_start))
        cond_temp = self.new_temp()
        self.emit(BinOpIR(dest=cond_temp, left=stmt.item_name, op="<", right=end_temp))
        self.emit(JumpIfFalse(condition=cond_temp, target=label_end))

        self.loop_stack.append((label_step, label_end))
        try:
            self.lower_stmt(stmt.body)
        finally:
            self.loop_stack.pop()

        self.emit(Label(name=label_step))
        one_temp = self.new_temp()
        self.emit(LoadConst(dest=one_temp, value=1))
        next_temp = self.new_temp()
        self.emit(BinOpIR(dest=next_temp, left=stmt.item_name, op="+", right=one_temp))
        self.emit(Copy(dest=stmt.item_name, src=next_temp))
        self.emit(Jump(target=label_start))

        self.emit(Label(name=label_end))

    def lower_repeat(self, stmt: RepeatStmt) -> None:
        count_temp = self.lower_expr(stmt.count)
        iter_temp = self.new_temp()
        self.emit(LoadConst(dest=iter_temp, value=0))

        label_start = self.new_label("repeat_start")
        label_step = self.new_label("repeat_step")
        label_end = self.new_label("repeat_end")

        self.emit(Label(name=label_start))
        cond_temp = self.new_temp()
        self.emit(BinOpIR(dest=cond_temp, left=iter_temp, op="<", right=count_temp))
        self.emit(JumpIfFalse(condition=cond_temp, target=label_end))

        self.loop_stack.append((label_step, label_end))
        try:
            self.lower_stmt(stmt.body)
        finally:
            self.loop_stack.pop()

        self.emit(Label(name=label_step))
        one_temp = self.new_temp()
        self.emit(LoadConst(dest=one_temp, value=1))
        next_temp = self.new_temp()
        self.emit(BinOpIR(dest=next_temp, left=iter_temp, op="+", right=one_temp))
        self.emit(Copy(dest=iter_temp, src=next_temp))
        self.emit(Jump(target=label_start))

        self.emit(Label(name=label_end))

    def lower_switch(self, stmt: SwitchStmt) -> None:
        expr_temp = self.lower_expr(stmt.expr)
        label_end = self.new_label("switch_end")

        # Prepare case labels
        case_labels = [self.new_label(f"case_{i}") for i in range(len(stmt.cases))]
        default_label = self.new_label("switch_default") if stmt.default_body is not None else label_end

        # Dispatch tests
        for i, case in enumerate(stmt.cases):
            for val_expr in case.values:
                val_temp = self.lower_expr(val_expr)
                eq_temp = self.new_temp()
                self.emit(BinOpIR(dest=eq_temp, left=expr_temp, op="==", right=val_temp))
                self.emit(JumpIfTrue(condition=eq_temp, target=case_labels[i]))

        self.emit(Jump(target=default_label))

        # Enclosing loop's continue label stays active
        enclosing_continue = self.loop_stack[-1][0] if self.loop_stack else None
        self.loop_stack.append((enclosing_continue, label_end))
        try:
            for i, case in enumerate(stmt.cases):
                self.emit(Label(name=case_labels[i]))
                for s in case.body:
                    self.lower_stmt(s)

            if stmt.default_body is not None:
                self.emit(Label(name=default_label))
                for s in stmt.default_body:
                    self.lower_stmt(s)
        finally:
            self.loop_stack.pop()

        self.emit(Label(name=label_end))

    def lower_expr(self, expr: Expr) -> str:
        if isinstance(expr, IntegerLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value=expr.value))
            return t
        elif isinstance(expr, FloatLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value=expr.value))
            return t
        elif isinstance(expr, CharLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value=expr.value, is_char=True))
            return t
        elif isinstance(expr, BooleanLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value=expr.value))
            return t
        elif isinstance(expr, StringLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value=expr.value))
            return t
        elif isinstance(expr, ScopeAccessExpr):
            t = self.new_temp()
            key = f"{expr.scope}::{expr.member}"
            val = self.enum_variants.get(key, self.enum_variants.get(expr.member, 0))
            self.emit(LoadConst(dest=t, value=val))
            return t
        elif isinstance(expr, IdentifierExpr):
            if expr.name in self.enum_variants and expr.name not in self.current_var_types and expr.name not in self.current_param_names:
                t = self.new_temp()
                self.emit(LoadConst(dest=t, value=self.enum_variants[expr.name]))
                return t
            if expr.name in self.constants and expr.name not in self.current_var_types and expr.name not in self.current_param_names:
                t = self.new_temp()
                self.emit(LoadConst(dest=t, value=self.constants[expr.name]))
                return t
            return expr.name
        elif isinstance(expr, MemberAccessExpr):
            obj_temp = self.lower_expr(expr.object)
            dest = self.new_temp()
            obj_t = self.current_var_types.get(obj_temp, "")
            if obj_t.startswith("*"):
                self.emit(IndirectGetFieldIR(dest=dest, ptr=obj_temp, field=expr.member))
            else:
                self.emit(GetFieldIR(dest=dest, object=obj_temp, field=expr.member))
            return dest
        elif isinstance(expr, StructInitExpr):
            dest = self.new_temp()
            self.emit(InitStructIR(dest=dest, struct_name=expr.struct_name))
            for field_name, field_val in expr.field_inits:
                val_temp = self.lower_expr(field_val)
                self.emit(SetFieldIR(object=dest, field=field_name, src=val_temp))
            return dest
        elif isinstance(expr, NullLiteral):
            t = self.new_temp()
            self.emit(LoadConst(dest=t, value="null"))
            return t
        elif isinstance(expr, IndexExpr):
            if hasattr(expr, "_overloaded_call"):
                return self.lower_expr(expr._overloaded_call)
            arr_temp = self.lower_expr(expr.array)
            idx_temp = self.lower_expr(expr.index)
            dest = self.new_temp()
            self.emit(GetIndexIR(dest=dest, array=arr_temp, index=idx_temp))
            return dest
        elif isinstance(expr, ArrayLiteralExpr):
            dest = self.new_temp()
            size = len(expr.elements)
            self.emit(InitArrayIR(dest=dest, elem_type="any", size=size))
            for i, el in enumerate(expr.elements):
                val_temp = self.lower_expr(el)
                idx_temp = self.new_temp()
                self.emit(LoadConst(dest=idx_temp, value=i))
                self.emit(SetIndexIR(array=dest, index=idx_temp, src=val_temp))
            return dest
        elif isinstance(expr, ArrayRepeatInitExpr):
            dest = self.new_temp()
            count = expr.count.value if isinstance(expr.count, IntegerLiteral) else 0
            self.emit(InitArrayIR(dest=dest, elem_type="any", size=count))
            val_temp = self.lower_expr(expr.value)
            for i in range(count):
                idx_temp = self.new_temp()
                self.emit(LoadConst(dest=idx_temp, value=i))
                self.emit(SetIndexIR(array=dest, index=idx_temp, src=val_temp))
            return dest
        elif isinstance(expr, AddressOfExpr):
            dest = self.new_temp()
            if isinstance(expr.operand, IdentifierExpr):
                self.emit(AddrOfIR(dest=dest, src=expr.operand.name))
            elif isinstance(expr.operand, IndexExpr):
                arr_temp = self.lower_expr(expr.operand.array)
                idx_temp = self.lower_expr(expr.operand.index)
                self.emit(AddrOfIndexIR(dest=dest, array=arr_temp, index=idx_temp))
            elif isinstance(expr.operand, MemberAccessExpr):
                obj = expr.operand
                path = []
                while isinstance(obj, MemberAccessExpr):
                    path.append(obj.member)
                    obj = obj.object
                if isinstance(obj, IdentifierExpr):
                    path.append(obj.name)
                    path.reverse()
                    src_path = ".".join(path)
                    self.emit(AddrOfIR(dest=dest, src=src_path))
                else:
                    op_temp = self.lower_expr(expr.operand)
                    self.emit(AddrOfIR(dest=dest, src=op_temp))
            else:
                op_temp = self.lower_expr(expr.operand)
                self.emit(AddrOfIR(dest=dest, src=op_temp))
            return dest
        elif isinstance(expr, DerefExpr):
            ptr_temp = self.lower_expr(expr.operand)
            dest = self.new_temp()
            self.emit(DerefIR(dest=dest, ptr=ptr_temp))
            return dest
        elif isinstance(expr, IndirectMemberAccessExpr):
            ptr_temp = self.lower_expr(expr.object)
            dest = self.new_temp()
            self.emit(IndirectGetFieldIR(dest=dest, ptr=ptr_temp, field=expr.member))
            return dest
        elif isinstance(expr, UnaryOp):
            operand_temp = self.lower_expr(expr.operand)
            dest = self.new_temp()
            self.emit(UnaryOpIR(dest=dest, op=expr.operator, src=operand_temp))
            return dest
        elif isinstance(expr, BinaryOp):
            if hasattr(expr, "_overloaded_call"):
                return self.lower_expr(expr._overloaded_call)
            left_temp = self.lower_expr(expr.left)
            right_temp = self.lower_expr(expr.right)
            dest = self.new_temp()
            self.emit(BinOpIR(dest=dest, left=left_temp, op=expr.operator, right=right_temp))
            return dest
        elif isinstance(expr, CallExpr):
            arg_temps = [self.lower_expr(arg) for arg in expr.args]
            for arg_temp in arg_temps:
                self.emit(ParamIR(arg=arg_temp))
            dest = self.new_temp()
            self.emit(CallIR(dest=dest, callee=expr.callee, num_args=len(arg_temps)))
            return dest
        elif isinstance(expr, MethodCallExpr):
            all_args = [expr.object] + expr.args
            arg_temps = [self.lower_expr(arg) for arg in all_args]
            for arg_temp in arg_temps:
                self.emit(ParamIR(arg=arg_temp))
            dest = self.new_temp()
            self.emit(CallIR(dest=dest, callee=expr.callee, num_args=len(arg_temps)))
            return dest
        elif isinstance(expr, SizeofExpr):
            dest = self.new_temp()
            sz = getattr(expr, "computed_size", 4)
            self.emit(LoadConst(dest=dest, value=sz))
            return dest
        elif isinstance(expr, CastExpr):
            src_temp = self.lower_expr(expr.expr)
            dest = self.new_temp()
            self.current_var_types[dest] = expr.target_type
            self.emit(CastIR(dest=dest, src=src_temp, target_type=expr.target_type))
            return dest
        else:
            raise NotImplementedError(f"Cannot lower expression: {expr}")
