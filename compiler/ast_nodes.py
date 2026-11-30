"""
Abstract Syntax Tree (AST) node definitions for the GPX programming language.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Any


class ASTNode:
    """Base class for all GPX AST nodes."""
    def accept(self, visitor: Any) -> Any:
        method_name = f"visit_{self.__class__.__name__}"
        visitor_fn = getattr(visitor, method_name, visitor.generic_visit)
        return visitor_fn(self)


# ---------------------------------------------------------
# Expressions
# ---------------------------------------------------------

@dataclass
class Expr(ASTNode):
    pass


@dataclass
class IntegerLiteral(Expr):
    value: int

    def __repr__(self) -> str:
        return f"Int({self.value})"


@dataclass
class FloatLiteral(Expr):
    value: float
    is_double: bool = True

    def __repr__(self) -> str:
        suffix = "d" if self.is_double else "f"
        return f"Float({self.value}{suffix})"


@dataclass
class CharLiteral(Expr):
    value: str

    def __repr__(self) -> str:
        return f"Char({self.value!r})"


@dataclass
class BooleanLiteral(Expr):
    value: bool

    def __repr__(self) -> str:
        return f"Bool({self.value})"


@dataclass
class StringLiteral(Expr):
    value: str

    def __repr__(self) -> str:
        return f"String({self.value!r})"


@dataclass
class IdentifierExpr(Expr):
    name: str

    def __repr__(self) -> str:
        return f"Var({self.name})"


@dataclass
class BinaryOp(Expr):
    left: Expr
    operator: str
    right: Expr

    def __repr__(self) -> str:
        return f"BinaryOp({self.left} {self.operator} {self.right})"


@dataclass
class UnaryOp(Expr):
    operator: str
    operand: Expr

    def __repr__(self) -> str:
        return f"UnaryOp({self.operator}{self.operand})"


@dataclass
class CallExpr(Expr):
    callee: str
    args: List[Expr]
    type_args: Optional[List[str]] = None

    def __repr__(self) -> str:
        args_str = ", ".join(repr(a) for a in self.args)
        t_str = f"<{', '.join(self.type_args)}>" if self.type_args else ""
        return f"Call({self.callee}{t_str}({args_str}))"


@dataclass
class MethodCallExpr(Expr):
    object: Expr
    method: str
    args: List[Expr]
    is_indirect: bool = False
    callee: Optional[str] = None
    type_args: Optional[List[str]] = None

    def __repr__(self) -> str:
        arrow = "->" if self.is_indirect else "."
        args_str = ", ".join(repr(a) for a in self.args)
        t_str = f"<{', '.join(self.type_args)}>" if self.type_args else ""
        return f"{self.object}{arrow}{self.method}{t_str}({args_str})"


@dataclass
class MemberAccessExpr(Expr):
    object: Expr
    member: str

    def __repr__(self) -> str:
        return f"{self.object}.{self.member}"


@dataclass
class NullLiteral(Expr):
    def __repr__(self) -> str:
        return "null"


@dataclass
class AddressOfExpr(Expr):
    operand: Expr

    def __repr__(self) -> str:
        return f"&{self.operand}"


@dataclass
class DerefExpr(Expr):
    operand: Expr

    def __repr__(self) -> str:
        return f"*{self.operand}"


@dataclass
class IndirectMemberAccessExpr(Expr):
    object: Expr
    member: str

    def __repr__(self) -> str:
        return f"{self.object}->{self.member}"


@dataclass
class StructInitExpr(Expr):
    struct_name: str
    field_inits: List[tuple[str, Expr]]
    type_args: Optional[List[str]] = None

    def __repr__(self) -> str:
        inits_str = ", ".join(f"{k}: {v}" for k, v in self.field_inits)
        t_str = f"<{', '.join(self.type_args)}>" if self.type_args else ""
        return f"{self.struct_name}{t_str} {{ {inits_str} }}"


@dataclass
class IndexExpr(Expr):
    array: Expr
    index: Expr

    def __repr__(self) -> str:
        return f"{self.array}[{self.index}]"


@dataclass
class ArrayLiteralExpr(Expr):
    elements: List[Expr]

    def __repr__(self) -> str:
        elems = ", ".join(repr(e) for e in self.elements)
        return f"[{elems}]"


@dataclass
class ArrayRepeatInitExpr(Expr):
    value: Expr
    count: Expr

    def __repr__(self) -> str:
        return f"[{self.value}; {self.count}]"


@dataclass
class SizeofExpr(Expr):
    type_name: Optional[str] = None
    expr: Optional[Expr] = None

    def __repr__(self) -> str:
        if self.type_name is not None:
            return f"sizeof({self.type_name})"
        return f"sizeof({self.expr})"


@dataclass
class CastExpr(Expr):
    expr: Expr
    target_type: str

    def __repr__(self) -> str:
        return f"Cast({self.expr} as {self.target_type})"


@dataclass
class ScopeAccessExpr(Expr):
    scope: str
    member: str

    def __repr__(self) -> str:
        return f"{self.scope}::{self.member}"


# ---------------------------------------------------------
# Statements & Declarations
# ---------------------------------------------------------

@dataclass
class Stmt(ASTNode):
    pass


@dataclass
class StructField:
    name: str
    type_name: str
    visibility: str = "pub"  # "pub" or "priv"

    def __repr__(self) -> str:
        vis_str = f"{self.visibility} " if self.visibility != "pub" else ""
        return f"{vis_str}{self.name}: {self.type_name}"


@dataclass
class StructDecl(Stmt):
    name: str
    fields: List[StructField]
    type_params: Optional[List[str]] = None
    implements: Optional[List[str]] = None

    def __repr__(self) -> str:
        fields_str = ", ".join(repr(f) for f in self.fields)
        t_str = f"<{', '.join(self.type_params)}>" if self.type_params else ""
        impl_str = f" implements {', '.join(self.implements)}" if self.implements else ""
        return f"StructDecl({self.name}{t_str}{impl_str} {{ {fields_str} }})"


@dataclass
class InterfaceMethod:
    name: str
    params: List[Param]
    return_type: str

    def __repr__(self) -> str:
        params_str = ", ".join(repr(p) for p in self.params)
        return f"fn {self.name}({params_str}) -> {self.return_type};"


@dataclass
class InterfaceDecl(Stmt):
    name: str
    methods: List[InterfaceMethod]
    type_params: Optional[List[str]] = None

    def __repr__(self) -> str:
        t_str = f"<{', '.join(self.type_params)}>" if self.type_params else ""
        m_str = " ".join(repr(m) for m in self.methods)
        return f"InterfaceDecl({self.name}{t_str} {{ {m_str} }})"


@dataclass
class UnionDecl(Stmt):
    name: str
    fields: List[StructField]

    def __repr__(self) -> str:
        fields_str = ", ".join(repr(f) for f in self.fields)
        return f"UnionDecl({self.name} {{ {fields_str} }})"


@dataclass
class VarDecl(Stmt):
    name: str
    type_annotation: Optional[str]
    initializer: Optional[Expr]

    def __repr__(self) -> str:
        t_str = f": {self.type_annotation}" if self.type_annotation else ""
        init_str = f" = {self.initializer}" if self.initializer else ""
        return f"VarDecl({self.name}{t_str}{init_str})"


@dataclass
class AssignStmt(Stmt):
    name: str
    value: Expr

    def __repr__(self) -> str:
        return f"Assign({self.name} = {self.value})"


@dataclass
class MemberAssignStmt(Stmt):
    object_name: str
    member: str
    value: Expr

    def __repr__(self) -> str:
        return f"MemberAssign({self.object_name}.{self.member} = {self.value})"


@dataclass
class DerefAssignStmt(Stmt):
    pointer: Expr
    value: Expr

    def __repr__(self) -> str:
        return f"DerefAssign(*{self.pointer} = {self.value})"


@dataclass
class IndirectMemberAssignStmt(Stmt):
    object_name: str
    member: str
    value: Expr

    def __repr__(self) -> str:
        return f"IndirectMemberAssign({self.object_name}->{self.member} = {self.value})"


@dataclass
class IndexAssignStmt(Stmt):
    array: Expr
    index: Expr
    value: Expr

    def __repr__(self) -> str:
        return f"IndexAssign({self.array}[{self.index}] = {self.value})"


@dataclass
class ReturnStmt(Stmt):
    value: Optional[Expr]

    def __repr__(self) -> str:
        return f"Return({self.value})"


@dataclass
class BreakStmt(Stmt):
    def __repr__(self) -> str:
        return "Break"


@dataclass
class ContinueStmt(Stmt):
    def __repr__(self) -> str:
        return "Continue"


@dataclass
class Block(Stmt):
    statements: List[Stmt]

    def __repr__(self) -> str:
        stmts = "\n  ".join(repr(s) for s in self.statements)
        return f"Block([\n  {stmts}\n])"


@dataclass
class IfStmt(Stmt):
    condition: Expr
    then_branch: Block
    else_branch: Optional[Stmt]  # Block or another IfStmt (else if)

    def __repr__(self) -> str:
        else_str = f", else={self.else_branch}" if self.else_branch else ""
        return f"If({self.condition}, then={self.then_branch}{else_str})"


@dataclass
class WhileStmt(Stmt):
    condition: Expr
    body: Block

    def __repr__(self) -> str:
        return f"While({self.condition}, body={self.body})"


@dataclass
class DoWhileStmt(Stmt):
    body: Block
    condition: Expr

    def __repr__(self) -> str:
        return f"DoWhile({self.body}, while={self.condition})"


@dataclass
class ForStmt(Stmt):
    init: Optional[Stmt]
    condition: Optional[Expr]
    update: Optional[Stmt]
    body: Block

    def __repr__(self) -> str:
        return f"For({self.init}; {self.condition}; {self.update} body={self.body})"


@dataclass
class ForEachStmt(Stmt):
    item_name: str
    start: Expr
    end: Expr
    body: Block

    def __repr__(self) -> str:
        return f"ForEach({self.item_name} in {self.start}..{self.end} body={self.body})"


@dataclass
class RepeatStmt(Stmt):
    count: Expr
    body: Block

    def __repr__(self) -> str:
        return f"Repeat({self.count} body={self.body})"


@dataclass
class ExprStmt(Stmt):
    expr: Expr

    def __repr__(self) -> str:
        return f"ExprStmt({self.expr})"


@dataclass
class ConstDecl(Stmt):
    name: str
    type_name: Optional[str]
    initializer: Expr

    def __repr__(self) -> str:
        return f"ConstDecl({self.name}: {self.type_name} = {self.initializer})"


@dataclass
class EnumVariant:
    name: str
    value: Optional[Expr] = None

    def __repr__(self) -> str:
        return f"{self.name} = {self.value}" if self.value else self.name


@dataclass
class EnumDecl(Stmt):
    name: str
    variants: List[EnumVariant]

    def __repr__(self) -> str:
        vars_str = ", ".join(repr(v) for v in self.variants)
        return f"EnumDecl({self.name} {{ {vars_str} }})"


@dataclass
class CaseClause(ASTNode):
    values: List[Expr]
    body: List[Stmt]

    def __repr__(self) -> str:
        vals = ", ".join(repr(v) for v in self.values)
        return f"Case({vals}: {self.body})"


@dataclass
class SwitchStmt(Stmt):
    expr: Expr
    cases: List[CaseClause]
    default_body: Optional[List[Stmt]] = None

    def __repr__(self) -> str:
        cases_str = ", ".join(repr(c) for c in self.cases)
        def_str = f", default={self.default_body}" if self.default_body else ""
        return f"Switch({self.expr}, cases=[{cases_str}]{def_str})"


@dataclass
class Param:
    name: str
    type_name: str

    def __repr__(self) -> str:
        return f"{self.name}: {self.type_name}"


@dataclass
class FunctionDecl(Stmt):
    name: str
    params: List[Param]
    return_type: str
    body: Optional[Block] = None
    receiver: Optional[Param] = None
    type_params: Optional[List[str]] = None
    visibility: str = "pub"  # "pub" or "priv"
    is_operator: bool = False
    operator_symbol: Optional[str] = None

    def __repr__(self) -> str:
        rec_str = f"({self.receiver}) " if self.receiver else ""
        t_str = f"<{', '.join(self.type_params)}>" if self.type_params else ""
        params_str = ", ".join(repr(p) for p in self.params)
        body_str = repr(self.body) if self.body else ";"
        return f"FnDecl({rec_str}{self.name}{t_str}({params_str}) -> {self.return_type} {body_str})"


@dataclass
class ImportSymbol:
    name: str
    alias: Optional[str] = None

    def __repr__(self) -> str:
        return f"{self.name} as {self.alias}" if self.alias else self.name


@dataclass
class ImportDecl(Stmt):
    path: str
    alias: Optional[str] = None
    symbols: Optional[List[ImportSymbol]] = None
    is_system: bool = False

    def __repr__(self) -> str:
        if self.symbols:
            syms_str = ", ".join(repr(s) for s in self.symbols)
            return f"Import({{ {syms_str} }} from \"{self.path}\")"
        if self.alias:
            return f"Import(\"{self.path}\" as {self.alias})"
        return f"Import(\"{self.path}\")"


@dataclass
class Program(ASTNode):
    declarations: List[Stmt]

    def __repr__(self) -> str:
        items = "\n".join(repr(d) for d in self.declarations)
        return f"Program(\n{items}\n)"
