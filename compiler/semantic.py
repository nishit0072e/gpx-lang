"""
Semantic Analysis and Type Checking for the GPX programming language.
"""

import difflib
from typing import Optional, Dict, Any, Iterable


def suggest_similar(target: str, candidates: Iterable[str]) -> str:
    """Returns formatted '. Did you mean '<name>'?' suggestion if a close match is found."""
    cand_list = [c for c in candidates if c and not c.startswith("_")] if candidates else []
    matches = difflib.get_close_matches(target, cand_list, n=1, cutoff=0.55)
    return f". Did you mean '{matches[0]}'?" if matches else ""

from compiler.ast_nodes import (
    Program, ASTNode, VarDecl, FunctionDecl, Param, Block,
    IfStmt, WhileStmt, DoWhileStmt, ForStmt, ForEachStmt, RepeatStmt,
    ReturnStmt, AssignStmt, MemberAssignStmt, ExprStmt,
    BinaryOp, UnaryOp, IntegerLiteral, FloatLiteral, CharLiteral,
    BooleanLiteral, StringLiteral, IdentifierExpr, CallExpr, Expr,
    StructDecl, UnionDecl, StructField, MemberAccessExpr, StructInitExpr,
    InterfaceDecl, InterfaceMethod,
    NullLiteral, AddressOfExpr, DerefExpr, IndirectMemberAccessExpr,
    DerefAssignStmt, IndirectMemberAssignStmt,
    IndexExpr, ArrayLiteralExpr, ArrayRepeatInitExpr, IndexAssignStmt,
    SizeofExpr, CastExpr, BreakStmt, ContinueStmt,
    ConstDecl, EnumDecl, CaseClause, SwitchStmt, ScopeAccessExpr,
    MethodCallExpr
)
from compiler.symbols import (
    Type, BYTE_TYPE, SHORT_TYPE, INT_TYPE, LONG_TYPE, CHAR_TYPE,
    FLOAT_TYPE, DOUBLE_TYPE, BOOL_TYPE, STRING_TYPE, VOID_TYPE,
    StructType, UnionType, PointerType, NULL_TYPE, ArrayType, EnumType,
    InterfaceType, InterfaceMethodSig,
    Symbol, ConstSymbol, FunctionSymbol, Scope, can_assign, common_numeric_type,
    compute_struct_layout, compute_union_layout
)


class SemanticError(Exception):
    def __init__(self, message: str, code: str = None):
        self.code = code
        if code:
            super().__init__(f"error[{code}]: {message}")
        else:
            super().__init__(f"Semantic error: {message}")


TYPE_MAP: Dict[str, Type] = {
    "bool": BOOL_TYPE,
    "byte": BYTE_TYPE,
    "short": SHORT_TYPE,
    "int": INT_TYPE,
    "long": LONG_TYPE,
    "char": CHAR_TYPE,
    "float": FLOAT_TYPE,
    "double": DOUBLE_TYPE,
    "string": STRING_TYPE,
    "void": VOID_TYPE,
    "Self": Type("Self"),
}


KNOWN_STRING_FUNCTIONS = {
    "strlen", "str_len", "str_concat", "substr", "str_char_at",
    "str_contains", "str_starts_with", "str_ends_with", "str_index_of",
    "int_to_str", "str_from_int", "str_to_int", "str_to_upper",
    "str_to_lower", "str_trim", "str_cmp", "char_to_str",
    "str_repeat", "str_replace", "str_is_empty"
}

KNOWN_MEMORY_FUNCTIONS = {
    "malloc", "calloc", "realloc", "free", "memcpy", "memset", "memcmp"
}

KNOWN_IO_FUNCTIONS = {
    "fopen", "fclose", "fread", "fwrite", "fseek", "ftell", "feof", "fflush",
    "read_file", "write_file", "append_file", "file_exists"
}

KNOWN_MATH_FUNCTIONS = {
    "sqrt", "pow", "abs", "fabs", "floor", "ceil", "round",
    "sin", "cos", "tan", "log", "exp", "min", "max"
}

KNOWN_MATH_CONSTANTS = {"PI", "E"}

KNOWN_DRAW_FUNCTIONS = {
    "draw_init", "draw_clear", "draw_set_pen", "draw_pen_up", "draw_pen_down",
    "draw_forward", "draw_backward", "draw_left", "draw_right",
    "draw_goto", "draw_line", "draw_rect", "draw_circle", "draw_text",
    "draw_render_ppm", "draw_render_svg", "draw_get_x", "draw_get_y", "draw_get_angle"
}

KNOWN_TIME_FUNCTIONS = {
    "time_now_ms", "time_now_sec", "sleep_ms"
}

KNOWN_ENV_FUNCTIONS = {
    "env_get", "env_os_name", "exit_process"
}


class SemanticAnalyzer:
    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.current_function: Optional[FunctionSymbol] = None
        self.current_struct: Optional[str] = None
        self.inferred_types: Dict[int, Type] = {}  # id(node) -> Type
        self.types: Dict[str, Type] = dict(TYPE_MAP)
        self.loop_depth: int = 0
        self.switch_depth: int = 0
        self._init_builtins()

    def _init_builtins(self):
        # Register built-in print function: takes any primitive, returns void
        print_sym = FunctionSymbol("print", [Type("any")], VOID_TYPE)
        self.global_scope.define(print_sym)
        # Register built-in printf function: format string + variadic arguments, returns void
        printf_sym = FunctionSymbol("printf", [STRING_TYPE], VOID_TYPE)
        self.global_scope.define(printf_sym)
        # Register built-in type / typeof: inspect runtime type, returns string
        type_sym = FunctionSymbol("type", [Type("any")], STRING_TYPE)
        self.global_scope.define(type_sym)
        typeof_sym = FunctionSymbol("typeof", [Type("any")], STRING_TYPE)
        self.global_scope.define(typeof_sym)

    def resolve_type(self, type_name: Optional[str]) -> Optional[Type]:
        if not type_name:
            return None
        type_name = type_name.strip()
        if type_name == "null":
            return NULL_TYPE
        if type_name.startswith("*"):
            base = self.resolve_type(type_name[1:])
            if not base:
                return None
            return PointerType(base)
        if type_name.startswith("[") and type_name.endswith("]"):
            inner = type_name[1:-1].strip()
            if ";" in inner:
                elem_part, size_part = inner.split(";", 1)
                elem_t = self.resolve_type(elem_part.strip())
                if not elem_t:
                    raise SemanticError(f"Unknown element type '{elem_part.strip()}' in '{type_name}'", "E001")
                try:
                    count = int(size_part.strip())
                except ValueError:
                    raise SemanticError(f"Invalid array size '{size_part.strip()}' in '{type_name}'", "E013")
                if count < 0:
                    raise SemanticError(f"Array size cannot be negative: {count}", "E013")
                return ArrayType(element_type=elem_t, count=count)
        return self.types.get(type_name)

    def analyze(self, program: Program) -> None:
        self.visit(program)

    def visit(self, node: ASTNode) -> Optional[Type]:
        method_name = f"visit_{node.__class__.__name__}"
        visitor = getattr(self, method_name, self.generic_visit)
        res = visitor(node)
        if isinstance(res, Type):
            self.inferred_types[id(node)] = res
        return res

    def generic_visit(self, node: ASTNode):
        raise NotImplementedError(f"No visitor method implemented for {node.__class__.__name__}")

    # -----------------------------------------------------
    # Top-Level & Scopes
    # -----------------------------------------------------

    def visit_Program(self, node: Program) -> None:
        # First pass part A: Register all interface, struct and union types
        for decl in node.declarations:
            if isinstance(decl, InterfaceDecl):
                if decl.name in self.types:
                    raise SemanticError(f"Duplicate type declaration '{decl.name}'", "E002")
                self.types[decl.name] = InterfaceType(name=decl.name, methods={})
            elif isinstance(decl, StructDecl):
                if decl.name in self.types:
                    raise SemanticError(f"Duplicate type declaration '{decl.name}'", "E002")
                self.types[decl.name] = StructType(name=decl.name, fields={}, implements=decl.implements or [])
            elif isinstance(decl, UnionDecl):
                if decl.name in self.types:
                    raise SemanticError(f"Duplicate type declaration '{decl.name}'", "E002")
                self.types[decl.name] = UnionType(name=decl.name, fields={})
            elif isinstance(decl, EnumDecl):
                if decl.name in self.types:
                    raise SemanticError(f"Duplicate type declaration '{decl.name}'", "E002")
                self.types[decl.name] = EnumType(name=decl.name, variants={})

        # First pass part B: Populate fields of structs, unions, and interface methods
        for decl in node.declarations:
            if isinstance(decl, InterfaceDecl):
                it = self.types[decl.name]
                methods = {}
                for m in decl.methods:
                    param_types = []
                    for p in m.params:
                        pt = self.resolve_type(p.type_name)
                        if not pt:
                            raise SemanticError(f"Unknown parameter type '{p.type_name}' in interface '{decl.name}' method '{m.name}'", "E001")
                        param_types.append(pt)
                    rt = self.resolve_type(m.return_type)
                    if not rt:
                        raise SemanticError(f"Unknown return type '{m.return_type}' in interface '{decl.name}' method '{m.name}'", "E001")
                    methods[m.name] = InterfaceMethodSig(name=m.name, param_types=param_types, return_type=rt)
                it.methods = methods

            elif isinstance(decl, StructDecl):
                st = self.types[decl.name]
                fields = {}
                visibilities = {}
                for f in decl.fields:
                    ft = self.resolve_type(f.type_name)
                    if not ft:
                        raise SemanticError(f"Unknown type '{f.type_name}' for field '{f.name}' in '{decl.name}'", "E001")
                    if f.name in fields:
                        raise SemanticError(f"Duplicate field '{f.name}' in '{decl.name}'", "E002")
                    fields[f.name] = ft
                    visibilities[f.name] = f.visibility
                st.fields = fields
                st.field_visibilities = visibilities
                st.implements = decl.implements or []
                st.size, st.alignment = compute_struct_layout(fields)

            elif isinstance(decl, UnionDecl):
                st = self.types[decl.name]
                fields = {}
                for f in decl.fields:
                    ft = self.resolve_type(f.type_name)
                    if not ft:
                        raise SemanticError(f"Unknown type '{f.type_name}' for field '{f.name}' in '{decl.name}'", "E001")
                    if f.name in fields:
                        raise SemanticError(f"Duplicate field '{f.name}' in '{decl.name}'", "E002")
                    fields[f.name] = ft
                st.fields = fields
                st.size, st.alignment = compute_union_layout(fields)

        # First pass part C: Collect all function signatures for forward references / recursion
        for decl in node.declarations:
            if isinstance(decl, FunctionDecl):
                param_types = []
                for p in decl.params:
                    ptype = self.resolve_type(p.type_name)
                    if not ptype:
                        raise SemanticError(f"Unknown parameter type '{p.type_name}' in function '{decl.name}'", "E001")
                    param_types.append(ptype)
                
                ret_type = self.resolve_type(decl.return_type)
                if not ret_type:
                    raise SemanticError(f"Unknown return type '{decl.return_type}' in function '{decl.name}'", "E001")

                if self.global_scope.is_local(decl.name):
                    existing = self.global_scope.resolve(decl.name)
                    if isinstance(existing, FunctionSymbol):
                        if existing.param_types != param_types or existing.return_type != ret_type:
                            raise SemanticError(f"Conflicting types in redeclaration of function '{decl.name}'", "E032")
                        continue
                    raise SemanticError(f"Duplicate declaration of function '{decl.name}'", "E002")

                fn_sym = FunctionSymbol(decl.name, param_types, ret_type)
                self.global_scope.define(fn_sym)

        # First pass part D: Validate interface implementation contracts
        for decl in node.declarations:
            if isinstance(decl, StructDecl) and decl.implements:
                for iface_name in decl.implements:
                    iface = self.types.get(iface_name)
                    if not iface or not isinstance(iface, InterfaceType):
                        raise SemanticError(f"Struct '{decl.name}' implements unknown interface '{iface_name}'", "E030")
                    for m_name, m_sig in iface.methods.items():
                        cand1 = f"{decl.name}_{m_name}"
                        cand2 = f"{decl.name}.{m_name}"
                        fn_sym = self.global_scope.resolve(cand1) or self.global_scope.resolve(cand2)
                        if not fn_sym or not isinstance(fn_sym, FunctionSymbol):
                            raise SemanticError(f"Struct '{decl.name}' does not implement required interface method '{m_name}' from interface '{iface_name}'", "E030")
                        if fn_sym.return_type.name != m_sig.return_type.name:
                            raise SemanticError(f"Method '{m_name}' in struct '{decl.name}' has return type '{fn_sym.return_type.name}', expected '{m_sig.return_type.name}' from interface '{iface_name}'", "E003")
                        if len(fn_sym.param_types) != len(m_sig.param_types):
                            raise SemanticError(f"Method '{m_name}' in struct '{decl.name}' has {len(fn_sym.param_types)} parameters, expected {len(m_sig.param_types)} from interface '{iface_name}'", "E043")

        # Second pass: Check declarations and function bodies
        for decl in node.declarations:
            self.visit(decl)

    def visit_InterfaceDecl(self, node: InterfaceDecl) -> None:
        pass

    def visit_FunctionDecl(self, node: FunctionDecl) -> None:
        fn_sym = self.global_scope.resolve(node.name)
        assert isinstance(fn_sym, FunctionSymbol)

        prev_func = self.current_function
        self.current_function = fn_sym
        prev_struct = self.current_struct

        # Detect enclosing struct context for private member access
        if node.receiver:
            base_type = node.receiver.type_name.lstrip("*").split("<")[0]
            self.current_struct = base_type
        elif "_" in node.name:
            prefix = node.name.split("_")[0]
            if prefix in self.types and isinstance(self.types[prefix], StructType):
                self.current_struct = prefix
        else:
            self.current_struct = None

        # Create scope for function body
        fn_scope = Scope(f"fn_{node.name}", parent=self.global_scope)
        self.current_scope = fn_scope

        # Define parameters in function scope
        for param, ptype in zip(node.params, fn_sym.param_types):
            if fn_scope.is_local(param.name):
                raise SemanticError(f"Duplicate parameter name '{param.name}' in function '{node.name}'")
            fn_scope.define(Symbol(name=param.name, type=ptype, kind="parameter"))

        # Visit body if present
        if node.body is not None:
            self.visit(node.body)

        # Restore scope and function context
        self.current_scope = self.global_scope
        self.current_function = prev_func
        self.current_struct = prev_struct

    def visit_Block(self, node: Block) -> None:
        block_scope = Scope("block", parent=self.current_scope)
        self.current_scope = block_scope

        for stmt in node.statements:
            self.visit(stmt)

        self.current_scope = block_scope.parent

    # -----------------------------------------------------
    # Declarations & Statements
    # -----------------------------------------------------

    def visit_StructDecl(self, node: StructDecl) -> None:
        pass

    def visit_UnionDecl(self, node: UnionDecl) -> None:
        pass

    def visit_VarDecl(self, node: VarDecl) -> None:
        if self.current_scope.is_local(node.name):
            raise SemanticError(f"Variable '{node.name}' is already declared in the current scope", "E033")

        annotated_type: Optional[Type] = None
        if node.type_annotation:
            annotated_type = self.resolve_type(node.type_annotation)
            if not annotated_type:
                raise SemanticError(f"Unknown type annotation '{node.type_annotation}' for variable '{node.name}'", "E001")

        init_type: Optional[Type] = None
        if node.initializer:
            init_type = self.visit(node.initializer)

        if annotated_type and init_type:
            lit_val = getattr(node.initializer, "value", None)
            if not can_assign(annotated_type, init_type, lit_val):
                raise SemanticError(
                    f"Type mismatch for variable '{node.name}': declared as '{annotated_type}', but cannot assign '{init_type}'",
                    "E003"
                )
            final_type = annotated_type
        elif annotated_type:
            final_type = annotated_type
        elif init_type:
            final_type = init_type
        else:
            raise SemanticError(f"Variable '{node.name}' must have either a type annotation or an initializer", "E027")

        self.current_scope.define(Symbol(name=node.name, type=final_type, kind="variable"))

    def visit_ConstDecl(self, node: ConstDecl) -> None:
        init_type = self.visit(node.initializer)
        final_type = init_type
        lit_val = getattr(node.initializer, "value", None)
        if node.type_name:
            annotated_t = self.resolve_type(node.type_name)
            if not annotated_t:
                raise SemanticError(f"Unknown type '{node.type_name}' in const declaration '{node.name}'", "E001")
            if not can_assign(annotated_t, init_type, lit_val):
                raise SemanticError(f"Type mismatch for const '{node.name}': declared as '{annotated_t}', got '{init_type}'", "E003")
            final_type = annotated_t
        self.current_scope.define(ConstSymbol(name=node.name, type=final_type, value=lit_val))

    def visit_EnumDecl(self, node: EnumDecl) -> None:
        variants_dict: Dict[str, int] = {}
        curr_val = 0
        for variant in node.variants:
            if variant.value is not None:
                val_t = self.visit(variant.value)
                if not getattr(val_t, "is_integer", False):
                    raise SemanticError(f"Enum variant '{variant.name}' value must be an integer constant", "E026")
                lit = getattr(variant.value, "value", None)
                if lit is None or not isinstance(lit, int):
                    raise SemanticError(f"Enum variant '{variant.name}' must be a compile-time integer constant", "E026")
                curr_val = lit
            variants_dict[variant.name] = curr_val
            curr_val += 1

        enum_t = self.types.get(node.name)
        if enum_t and isinstance(enum_t, EnumType):
            enum_t.variants = variants_dict
        else:
            enum_t = EnumType(name=node.name, variants=variants_dict)
            self.types[node.name] = enum_t
        for v_name, v_val in variants_dict.items():
            self.current_scope.define(ConstSymbol(name=v_name, type=enum_t, value=v_val))

    def visit_AssignStmt(self, node: AssignStmt) -> None:
        sym = self.current_scope.resolve(node.name)
        if not sym:
            raise SemanticError(f"Cannot assign to undeclared variable '{node.name}'", "E004")
        if sym.kind == "function":
            raise SemanticError(f"Cannot reassign function '{node.name}'", "E006")
        if sym.kind == "constant":
            raise SemanticError(f"Cannot assign to constant '{node.name}'", "E014")

        val_type = self.visit(node.value)
        lit_val = getattr(node.value, "value", None)
        if not can_assign(sym.type, val_type, lit_val):
            raise SemanticError(
                f"Type mismatch: cannot assign value of type '{val_type}' to variable '{node.name}' of type '{sym.type}'",
                "E003"
            )

    def visit_MemberAssignStmt(self, node: MemberAssignStmt) -> None:
        sym = self.current_scope.resolve(node.object_name)
        if not sym:
            raise SemanticError(f"Cannot assign member on undeclared variable '{node.object_name}'", "E004")
        obj_t = sym.type
        is_ptr = isinstance(obj_t, PointerType) and isinstance(obj_t.base_type, (StructType, UnionType))
        if is_ptr:
            obj_t = obj_t.base_type
        elif not isinstance(obj_t, (StructType, UnionType)):
            raise SemanticError(
                f"Cannot assign member '{node.member}' on non-struct/non-union variable '{node.object_name}' of type '{sym.type}'",
                "E006"
            )
        expected_t = None
        if node.member in obj_t.fields:
            vis = getattr(obj_t, "field_visibilities", {}).get(node.member, "pub")
            if vis == "priv" and self.current_struct != obj_t.name:
                raise SemanticError(f"Cannot access private field '{node.member}' of struct '{obj_t.name}' outside its methods", "E011")
            expected_t = obj_t.fields[node.member]
        else:
            # Check embedded structs for composition-based inheritance
            for sub_f, sub_t in obj_t.fields.items():
                if isinstance(sub_t, (StructType, UnionType)) and node.member in sub_t.fields:
                    node.object_name = f"{node.object_name}.{sub_f}"
                    expected_t = sub_t.fields[node.member]
                    break
        if expected_t is None:
            raise SemanticError(f"Type '{obj_t.name}' has no member named '{node.member}'", "E012")
        val_t = self.visit(node.value)
        lit_val = getattr(node.value, "value", None)
        if not can_assign(expected_t, val_t, lit_val):
            raise SemanticError(
                f"Type mismatch: cannot assign value of type '{val_t}' to member '{node.member}' of type '{expected_t}'",
                "E003"
            )

    def visit_DerefAssignStmt(self, node: DerefAssignStmt) -> None:
        ptr_t = self.visit(node.pointer)
        if not isinstance(ptr_t, PointerType):
            raise SemanticError(f"Cannot dereference non-pointer expression of type '{ptr_t}' in assignment", "E040")
        if ptr_t.base_type == VOID_TYPE:
            raise SemanticError("Cannot store through a void pointer ('*void')", "E015")
        val_t = self.visit(node.value)
        lit_val = getattr(node.value, "value", None)
        if not can_assign(ptr_t.base_type, val_t, lit_val):
            raise SemanticError(f"Cannot assign value of type '{val_t}' to pointer target of type '{ptr_t.base_type}'", "E003")

    def visit_IndirectMemberAssignStmt(self, node: IndirectMemberAssignStmt) -> None:
        sym = self.current_scope.resolve(node.object_name)
        if not sym:
            raise SemanticError(f"Cannot assign member on undeclared variable '{node.object_name}'", "E004")
        ptr_t = sym.type
        if not isinstance(ptr_t, PointerType) or not isinstance(ptr_t.base_type, (StructType, UnionType)):
            raise SemanticError(f"Variable '{node.object_name}' is not a pointer to a struct or union, got '{ptr_t}'", "E006")
        st = ptr_t.base_type
        if node.member not in st.fields:
            raise SemanticError(f"Type '{st.name}' has no member '{node.member}'", "E012")
        field_t = st.fields[node.member]
        val_t = self.visit(node.value)
        lit_val = getattr(node.value, "value", None)
        if not can_assign(field_t, val_t, lit_val):
            raise SemanticError(f"Cannot assign value of type '{val_t}' to field '{node.member}' of type '{field_t}'", "E003")

    def visit_IndexAssignStmt(self, node: IndexAssignStmt) -> None:
        arr_t = self.visit(node.array)
        if arr_t == STRING_TYPE:
            raise SemanticError("Cannot mutate characters in immutable string; use string manipulation functions instead", "E039")
        if isinstance(arr_t, PointerType):
            if arr_t.base_type == VOID_TYPE:
                raise SemanticError("Cannot index void pointer ('*void')", "E038")
            idx_t = self.visit(node.index)
            if not idx_t.is_integer:
                raise SemanticError(f"Pointer index must be an integer, got '{idx_t}'", "E007")
            val_t = self.visit(node.value)
            lit_val = getattr(node.value, "value", None)
            if not can_assign(arr_t.base_type, val_t, lit_val):
                raise SemanticError(f"Type mismatch: cannot assign value of type '{val_t}' to pointer element of type '{arr_t.base_type}'", "E003")
            return
        if not isinstance(arr_t, ArrayType):
            raise SemanticError(f"Cannot index non-array type '{arr_t}' in assignment", "E007")
        idx_t = self.visit(node.index)
        if not idx_t.is_integer:
            raise SemanticError(f"Array index must be an integer, got '{idx_t}'", "E007")
        if isinstance(node.index, IntegerLiteral):
            if node.index.value < 0 or node.index.value >= arr_t.count:
                raise SemanticError(f"Array index {node.index.value} out of bounds for array of size {arr_t.count}", "E021")
        val_t = self.visit(node.value)
        lit_val = getattr(node.value, "value", None)
        if not can_assign(arr_t.element_type, val_t, lit_val):
            raise SemanticError(
                f"Type mismatch: cannot assign value of type '{val_t}' to array element of type '{arr_t.element_type}'",
                "E003"
            )

    def visit_ReturnStmt(self, node: ReturnStmt) -> None:
        if self.current_function is None:
            # Script-level return (allowed in top-level scripts)
            if node.value:
                self.visit(node.value)
            return

        expected_ret = self.current_function.return_type
        if node.value is None:
            if expected_ret != VOID_TYPE:
                raise SemanticError(f"Function '{self.current_function.name}' must return a value of type '{expected_ret}'", "E008")
        else:
            actual_ret = self.visit(node.value)
            lit_val = getattr(node.value, "value", None)
            if not can_assign(expected_ret, actual_ret, lit_val):
                raise SemanticError(
                    f"Function '{self.current_function.name}' expected return type '{expected_ret}', got '{actual_ret}'",
                    "E003"
                )

    def visit_IfStmt(self, node: IfStmt) -> None:
        cond_type = self.visit(node.condition)
        if cond_type != BOOL_TYPE:
            raise SemanticError(f"Condition in 'if' statement must evaluate to 'bool', got '{cond_type}'", "E009")
        self.visit(node.then_branch)
        if node.else_branch:
            self.visit(node.else_branch)

    def visit_WhileStmt(self, node: WhileStmt) -> None:
        cond_type = self.visit(node.condition)
        if cond_type != BOOL_TYPE:
            raise SemanticError(f"Condition in 'while' loop must evaluate to 'bool', got '{cond_type}'", "E009")
        self.loop_depth += 1
        try:
            self.visit(node.body)
        finally:
            self.loop_depth -= 1

    def visit_DoWhileStmt(self, node: DoWhileStmt) -> None:
        self.loop_depth += 1
        try:
            self.visit(node.body)
        finally:
            self.loop_depth -= 1
        cond_type = self.visit(node.condition)
        if cond_type != BOOL_TYPE:
            raise SemanticError(f"Condition in 'do-while' loop must evaluate to 'bool', got '{cond_type}'", "E009")

    def visit_ForStmt(self, node: ForStmt) -> None:
        loop_scope = Scope("for", parent=self.current_scope)
        self.current_scope = loop_scope

        if node.init:
            self.visit(node.init)
        if node.condition:
            cond_type = self.visit(node.condition)
            if cond_type != BOOL_TYPE:
                raise SemanticError(f"Condition in 'for' loop must evaluate to 'bool', got '{cond_type}'", "E009")
        if node.update:
            self.visit(node.update)
        
        self.loop_depth += 1
        try:
            self.visit(node.body)
        finally:
            self.loop_depth -= 1

        self.current_scope = loop_scope.parent

    def visit_ForEachStmt(self, node: ForEachStmt) -> None:
        start_t = self.visit(node.start)
        end_t = self.visit(node.end)
        if not getattr(start_t, "is_integer", False) or not getattr(end_t, "is_integer", False):
            raise SemanticError(f"Range bounds in 'for-in' loop must be integers, got '{start_t}' and '{end_t}'", "E009")

        loop_scope = Scope("for_each", parent=self.current_scope)
        self.current_scope = loop_scope
        loop_scope.define(Symbol(name=node.item_name, type=INT_TYPE, kind="variable"))

        self.loop_depth += 1
        try:
            self.visit(node.body)
        finally:
            self.loop_depth -= 1

        self.current_scope = loop_scope.parent

    def visit_RepeatStmt(self, node: RepeatStmt) -> None:
        count_t = self.visit(node.count)
        if not getattr(count_t, "is_integer", False):
            raise SemanticError(f"Repeat count must be an integer, got '{count_t}'", "E018")

        self.loop_depth += 1
        try:
            self.visit(node.body)
        finally:
            self.loop_depth -= 1

    def visit_SwitchStmt(self, node: SwitchStmt) -> None:
        cond_t = self.visit(node.expr)
        if not (getattr(cond_t, "is_integer", False) or cond_t == CHAR_TYPE or cond_t == BOOL_TYPE or isinstance(cond_t, EnumType)):
            raise SemanticError(f"Switch expression must evaluate to integer, char, bool, or enum, got '{cond_t}'", "E016")
        self.switch_depth += 1
        try:
            for case in node.cases:
                for val_expr in case.values:
                    val_t = self.visit(val_expr)
                    lit = getattr(val_expr, "value", None)
                    if not can_assign(cond_t, val_t, lit) and not can_assign(val_t, cond_t):
                        raise SemanticError(f"Case value type '{val_t}' incompatible with switch expression type '{cond_t}'", "E017")
                for stmt in case.body:
                    self.visit(stmt)
            if node.default_body:
                for stmt in node.default_body:
                    self.visit(stmt)
        finally:
            self.switch_depth -= 1

    def visit_BreakStmt(self, node: BreakStmt) -> None:
        if self.loop_depth <= 0 and self.switch_depth <= 0:
            raise SemanticError("'break' statement cannot be used outside of a loop or switch", "E010")

    def visit_ContinueStmt(self, node: ContinueStmt) -> None:
        if self.loop_depth <= 0:
            raise SemanticError("'continue' statement cannot be used outside of a loop", "E010")

    def visit_ExprStmt(self, node: ExprStmt) -> None:
        self.visit(node.expr)

    # -----------------------------------------------------
    # Expressions
    # -----------------------------------------------------

    def visit_IntegerLiteral(self, node: IntegerLiteral) -> Type:
        return INT_TYPE

    def visit_FloatLiteral(self, node: FloatLiteral) -> Type:
        return DOUBLE_TYPE if getattr(node, "is_double", True) else FLOAT_TYPE

    def visit_CharLiteral(self, node: CharLiteral) -> Type:
        return CHAR_TYPE

    def visit_BooleanLiteral(self, node: BooleanLiteral) -> Type:
        return BOOL_TYPE

    def visit_StringLiteral(self, node: StringLiteral) -> Type:
        return STRING_TYPE

    def visit_ScopeAccessExpr(self, node: ScopeAccessExpr) -> Type:
        enum_t = self.types.get(node.scope)
        if not enum_t or not isinstance(enum_t, EnumType):
            raise SemanticError(f"Type '{node.scope}' is not an enum in scope access '{node.scope}::{node.member}'", "E035")
        if node.member not in enum_t.variants:
            raise SemanticError(f"Enum '{node.scope}' has no variant named '{node.member}'", "E035")
        return enum_t

    def visit_IdentifierExpr(self, node: IdentifierExpr) -> Type:
        sym = self.current_scope.resolve(node.name)
        if not sym:
            if node.name in KNOWN_MATH_CONSTANTS:
                raise SemanticError(f"Undefined constant '{node.name}'. Standard math constants require '#include <math.gpx>'", "E034")
            candidates = set(self.current_scope.symbols.keys()) | set(self.global_scope.symbols.keys()) | set(self.types.keys())
            hint = suggest_similar(node.name, candidates)
            raise SemanticError(f"Undefined identifier '{node.name}'{hint}", "E004")
        return sym.type

    def visit_MemberAccessExpr(self, node: MemberAccessExpr) -> Type:
        obj_t = self.visit(node.object)
        is_ptr = isinstance(obj_t, PointerType) and isinstance(obj_t.base_type, (StructType, UnionType))
        if is_ptr:
            obj_t = obj_t.base_type
        elif not isinstance(obj_t, (StructType, UnionType)):
            raise SemanticError(f"Cannot access member '{node.member}' on non-struct/non-union type '{obj_t}'", "E006")
        if node.member not in obj_t.fields:
            # Check embedded structs for composition-based inheritance
            for sub_f, sub_t in obj_t.fields.items():
                if isinstance(sub_t, (StructType, UnionType)) and node.member in sub_t.fields:
                    node.object = MemberAccessExpr(object=node.object, member=sub_f)
                    return sub_t.fields[node.member]
            hint = suggest_similar(node.member, obj_t.fields.keys())
            raise SemanticError(f"Type '{obj_t.name}' has no member named '{node.member}'{hint}", "E012")
        vis = getattr(obj_t, "field_visibilities", {}).get(node.member, "pub")
        if vis == "priv" and self.current_struct != obj_t.name:
            raise SemanticError(f"Cannot access private field '{node.member}' of struct '{obj_t.name}' outside its methods", "E011")
        return obj_t.fields[node.member]

    def visit_StructInitExpr(self, node: StructInitExpr) -> Type:
        st = self.types.get(node.struct_name)
        if not st or not isinstance(st, (StructType, UnionType)):
            raise SemanticError(f"Unknown struct/union type '{node.struct_name}' in initializer", "E036")
        for f_name, f_expr in node.field_inits:
            if f_name not in st.fields:
                raise SemanticError(f"Field '{f_name}' is not a member of '{node.struct_name}'", "E036")
            exp_t = st.fields[f_name]
            act_t = self.visit(f_expr)
            lit_val = getattr(f_expr, "value", None)
            if not can_assign(exp_t, act_t, lit_val):
                raise SemanticError(f"Type mismatch for field '{f_name}': expected '{exp_t}', got '{act_t}'", "E003")
        return st

    def visit_NullLiteral(self, node: NullLiteral) -> Type:
        return NULL_TYPE

    def visit_AddressOfExpr(self, node: AddressOfExpr) -> Type:
        if not isinstance(node.operand, (IdentifierExpr, MemberAccessExpr, DerefExpr, IndirectMemberAccessExpr, IndexExpr)):
            raise SemanticError(f"Cannot take address of non-lvalue expression '{node.operand}'", "E037")
        operand_t = self.visit(node.operand)
        return PointerType(operand_t)

    def visit_IndexExpr(self, node: IndexExpr) -> Type:
        arr_t = self.visit(node.array)
        st_cand = arr_t.base_type if isinstance(arr_t, PointerType) and isinstance(arr_t.base_type, StructType) else arr_t
        if isinstance(st_cand, StructType):
            cand = f"{st_cand.name}_operator_index"
            fn_sym = self.current_scope.resolve(cand)
            if fn_sym and isinstance(fn_sym, FunctionSymbol):
                node._overloaded_call = CallExpr(callee=cand, args=[node.array, node.index])
                return fn_sym.return_type
        if arr_t == STRING_TYPE:
            idx_t = self.visit(node.index)
            if not idx_t.is_integer:
                raise SemanticError(f"String index must be an integer, got '{idx_t}'", "E020")
            return CHAR_TYPE
        if isinstance(arr_t, PointerType):
            if arr_t.base_type == VOID_TYPE:
                raise SemanticError("Cannot index void pointer ('*void')", "E038")
            idx_t = self.visit(node.index)
            if not idx_t.is_integer:
                raise SemanticError(f"Pointer index must be an integer, got '{idx_t}'", "E007")
            return arr_t.base_type
        if not isinstance(arr_t, ArrayType):
            raise SemanticError(f"Cannot index non-array type '{arr_t}'", "E007")
        idx_t = self.visit(node.index)
        if not idx_t.is_integer:
            raise SemanticError(f"Array index must be an integer, got '{idx_t}'", "E007")
        if isinstance(node.index, IntegerLiteral):
            if node.index.value < 0 or node.index.value >= arr_t.count:
                raise SemanticError(f"Array index {node.index.value} out of bounds for array of size {arr_t.count}", "E021")
        return arr_t.element_type

    def visit_ArrayLiteralExpr(self, node: ArrayLiteralExpr) -> Type:
        if not node.elements:
            raise SemanticError("Cannot infer type of empty array literal; type annotation required", "E022")
        first_t = self.visit(node.elements[0])
        for i, elem in enumerate(node.elements[1:], start=1):
            elem_t = self.visit(elem)
            lit_val = getattr(elem, "value", None)
            if not can_assign(first_t, elem_t, lit_val):
                raise SemanticError(f"Array element {i} type mismatch: expected '{first_t}', got '{elem_t}'", "E003")
        return ArrayType(element_type=first_t, count=len(node.elements))

    def visit_ArrayRepeatInitExpr(self, node: ArrayRepeatInitExpr) -> Type:
        val_t = self.visit(node.value)
        count_t = self.visit(node.count)
        if not count_t.is_integer:
            raise SemanticError(f"Array repeat count must be an integer, got '{count_t}'", "E018")
        if not isinstance(node.count, IntegerLiteral):
            raise SemanticError("Array repeat count must be a compile-time integer constant", "E018")
        if node.count.value < 0:
            raise SemanticError(f"Array repeat count cannot be negative: {node.count.value}", "E018")
        return ArrayType(element_type=val_t, count=node.count.value)

    def visit_DerefExpr(self, node: DerefExpr) -> Type:
        operand_t = self.visit(node.operand)
        if not isinstance(operand_t, PointerType):
            raise SemanticError(f"Cannot dereference non-pointer type '{operand_t}'", "E040")
        if operand_t.base_type == VOID_TYPE:
            raise SemanticError("Cannot dereference a void pointer ('*void')", "E015")
        return operand_t.base_type

    def visit_IndirectMemberAccessExpr(self, node: IndirectMemberAccessExpr) -> Type:
        ptr_t = self.visit(node.object)
        if not isinstance(ptr_t, PointerType) or not isinstance(ptr_t.base_type, (StructType, UnionType)):
            raise SemanticError(f"Cannot access member '{node.member}' on non-struct pointer '{ptr_t}'", "E041")
        st = ptr_t.base_type
        if node.member not in st.fields:
            # Check embedded structs for composition-based inheritance
            for sub_f, sub_t in st.fields.items():
                if isinstance(sub_t, (StructType, UnionType)) and node.member in sub_t.fields:
                    node.object = IndirectMemberAccessExpr(object=node.object, member=sub_f)
                    return sub_t.fields[node.member]
            raise SemanticError(f"Type '{st.name}' has no member named '{node.member}'", "E012")
        vis = getattr(st, "field_visibilities", {}).get(node.member, "pub")
        if vis == "priv" and self.current_struct != st.name:
            raise SemanticError(f"Cannot access private field '{node.member}' of struct '{st.name}' outside its methods", "E011")
        return st.fields[node.member]

    def visit_UnaryOp(self, node: UnaryOp) -> Type:
        operand_type = self.visit(node.operand)
        if node.operator == "-":
            if not operand_type.is_numeric:
                raise SemanticError(f"Unary '-' operator requires numeric type, got '{operand_type}'", "E024")
            # If smaller than int, promote to int
            if operand_type in (BYTE_TYPE, SHORT_TYPE, CHAR_TYPE):
                return INT_TYPE
            return operand_type
        elif node.operator == "!":
            if operand_type != BOOL_TYPE:
                raise SemanticError(f"Unary '!' operator requires 'bool', got '{operand_type}'", "E024")
            return BOOL_TYPE
        elif node.operator == "~":
            if not getattr(operand_type, "is_integer", False):
                raise SemanticError(f"Bitwise NOT operator '~' requires integer or enum type, got '{operand_type}'", "E024")
            if operand_type in (BYTE_TYPE, SHORT_TYPE, CHAR_TYPE):
                return INT_TYPE
            return operand_type
        raise SemanticError(f"Unsupported unary operator '{node.operator}'", "E024")

    def visit_BinaryOp(self, node: BinaryOp) -> Type:
        left_t = self.visit(node.left)
        right_t = self.visit(node.right)

        # Check for overloaded operator method on struct (e.g. fn (self: Point) + (other: Point))
        st_cand = left_t.base_type if isinstance(left_t, PointerType) and isinstance(left_t.base_type, StructType) else left_t
        if isinstance(st_cand, StructType):
            OP_NAMES = {
                "+": "add", "-": "sub", "*": "mul", "/": "div", "%": "mod",
                "==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"
            }
            op_name = OP_NAMES.get(node.operator)
            if op_name:
                cand = f"{st_cand.name}_operator_{op_name}"
                fn_sym = self.current_scope.resolve(cand)
                if fn_sym and isinstance(fn_sym, FunctionSymbol):
                    node._overloaded_call = CallExpr(callee=cand, args=[node.left, node.right])
                    return fn_sym.return_type

        # Arithmetic operators: +, -, *, /, %
        if node.operator in ("+", "-", "*", "/", "%"):
            if node.operator == "+":
                if left_t == STRING_TYPE and right_t == STRING_TYPE:
                    return STRING_TYPE
            if not left_t.is_numeric or not right_t.is_numeric:
                raise SemanticError(
                    f"Operator '{node.operator}' only operates on numeric operands or string concatenation with '+', got '{left_t}' and '{right_t}'",
                    "E025"
                )
            if node.operator == "%" and (left_t.is_float or right_t.is_float):
                raise SemanticError(
                    f"Modulo operator '%' is not supported for floating-point types '{left_t}' and '{right_t}'",
                    "E025"
                )
            res_t = common_numeric_type(left_t, right_t)
            return res_t if res_t else INT_TYPE

        # Bitwise operators: &, |, ^, <<, >>
        if node.operator in ("&", "|", "^", "<<", ">>"):
            if not getattr(left_t, "is_integer", False) or not getattr(right_t, "is_integer", False):
                raise SemanticError(
                    f"Bitwise operator '{node.operator}' requires integer or enum operands, got '{left_t}' and '{right_t}'",
                    "E025"
                )
            res_t = common_numeric_type(left_t, right_t)
            return res_t if res_t else INT_TYPE

        # Relational operators: <, <=, >, >=
        if node.operator in ("<", "<=", ">", ">="):
            if left_t == STRING_TYPE and right_t == STRING_TYPE:
                return BOOL_TYPE
            if not left_t.is_numeric or not right_t.is_numeric:
                raise SemanticError(
                    f"Comparison '{node.operator}' only operates on numeric or string operands, got '{left_t}' and '{right_t}'",
                    "E025"
                )
            return BOOL_TYPE

        # Equality operators: ==, !=
        if node.operator in ("==", "!="):
            if left_t == STRING_TYPE and right_t == STRING_TYPE:
                return BOOL_TYPE
            if left_t.is_numeric and right_t.is_numeric:
                return BOOL_TYPE
            if (isinstance(left_t, PointerType) or left_t == NULL_TYPE) and (isinstance(right_t, PointerType) or right_t == NULL_TYPE):
                return BOOL_TYPE
            if left_t != right_t:
                raise SemanticError(
                    f"Cannot compare different types '{left_t}' and '{right_t}' with '{node.operator}'",
                    "E003"
                )
            return BOOL_TYPE

        # Logical operators: &&, ||
        if node.operator in ("&&", "||"):
            if left_t != BOOL_TYPE or right_t != BOOL_TYPE:
                raise SemanticError(
                    f"Logical operator '{node.operator}' requires 'bool' operands, got '{left_t}' and '{right_t}'",
                    "E025"
                )
            return BOOL_TYPE

        raise SemanticError(f"Unsupported binary operator '{node.operator}'", "E025")

    def visit_CallExpr(self, node: CallExpr) -> Type:
        sym = self.current_scope.resolve(node.callee)
        if not sym:
            if node.callee in KNOWN_STRING_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. String library operations require '#include <string.gpx>'", "E005")
            if node.callee in KNOWN_MEMORY_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. Dynamic memory operations require '#include <memory.gpx>'", "E005")
            if node.callee in KNOWN_IO_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. Standard I/O operations require '#include <io.gpx>'", "E005")
            if node.callee in KNOWN_MATH_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. Standard math operations require '#include <math.gpx>'", "E005")
            if node.callee in KNOWN_DRAW_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. 2D Turtle Graphics operations require '#include <draw.gpx>'", "E005")
            if node.callee in KNOWN_TIME_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. Standard time library operations require '#include <time.gpx>'", "E005")
            if node.callee in KNOWN_ENV_FUNCTIONS:
                raise SemanticError(f"Undefined function '{node.callee}'. Standard env library operations require '#include <env.gpx>'", "E005")
            fn_candidates = [k for k, v in self.global_scope.symbols.items() if isinstance(v, FunctionSymbol)]
            fn_candidates += list(KNOWN_STRING_FUNCTIONS | KNOWN_MEMORY_FUNCTIONS | KNOWN_IO_FUNCTIONS | KNOWN_MATH_FUNCTIONS)
            hint = suggest_similar(node.callee, fn_candidates)
            raise SemanticError(f"Call to undefined function '{node.callee}'{hint}", "E005")
        if not isinstance(sym, FunctionSymbol):
            raise SemanticError(f"'{node.callee}' is a {sym.kind}, not a callable function", "E006")

        # Special handling for built-in print (variadic: accepts 0 or more arguments)
        if sym.name == "print":
            for arg in node.args:
                self.visit(arg)
            return VOID_TYPE

        # Special handling for built-in printf (variadic)
        if sym.name == "printf":
            if len(node.args) < 1:
                raise SemanticError(f"'printf' requires at least 1 format string argument", "E043")
            fmt_type = self.visit(node.args[0])
            if fmt_type != STRING_TYPE:
                raise SemanticError(f"'printf' first argument must be a string format, got '{fmt_type}'", "E042")
            for arg in node.args[1:]:
                self.visit(arg)
            return VOID_TYPE

        if len(node.args) != len(sym.param_types):
            raise SemanticError(
                f"Function '{node.callee}' expects {len(sym.param_types)} arguments, got {len(node.args)}",
                "E043"
            )

        for i, (arg_expr, expected_t) in enumerate(zip(node.args, sym.param_types)):
            actual_t = self.visit(arg_expr)
            lit_val = getattr(arg_expr, "value", None)
            if not can_assign(expected_t, actual_t, lit_val):
                raise SemanticError(
                    f"Function '{node.callee}' argument {i + 1} expects type '{expected_t}', got '{actual_t}'",
                    "E044"
                )

        return sym.return_type

    def visit_MethodCallExpr(self, node: MethodCallExpr) -> Type:
        obj_t = self.visit(node.object)
        is_ptr = isinstance(obj_t, PointerType)
        struct_name = ""
        if is_ptr:
            if isinstance(obj_t.base_type, (StructType, UnionType)):
                struct_name = obj_t.base_type.name
        elif isinstance(obj_t, (StructType, UnionType)):
            struct_name = obj_t.name

        if not struct_name:
            raise SemanticError(f"Cannot call method '{node.method}' on non-struct type '{obj_t}'", "E041")

        callee = f"{struct_name}_{node.method}"
        sym = self.current_scope.resolve(callee)
        if not sym or not isinstance(sym, FunctionSymbol):
            # Check embedded structs for inherited methods
            st = self.types.get(struct_name)
            if st and isinstance(st, StructType):
                for sub_f, sub_t in st.fields.items():
                    sub_st_name = sub_t.name if isinstance(sub_t, StructType) else (sub_t.base_type.name if isinstance(sub_t, PointerType) and isinstance(sub_t.base_type, StructType) else "")
                    if sub_st_name:
                        sub_callee = f"{sub_st_name}_{node.method}"
                        sub_sym = self.current_scope.resolve(sub_callee)
                        if sub_sym and isinstance(sub_sym, FunctionSymbol):
                            node.object = MemberAccessExpr(object=node.object, member=sub_f)
                            struct_name = sub_st_name
                            callee = sub_callee
                            sym = sub_sym
                            obj_t = sub_t
                            is_ptr = isinstance(obj_t, PointerType)
                            break
            if not sym or not isinstance(sym, FunctionSymbol):
                raise SemanticError(f"Type '{struct_name}' has no method '{node.method}' (looked up '{callee}')", "E012")

        node.callee = callee
        if len(sym.param_types) == 0:
            raise SemanticError(f"Method '{callee}' is missing a receiver parameter", "E043")

        expected_rec_t = sym.param_types[0]
        if isinstance(expected_rec_t, PointerType) and not is_ptr:
            if expected_rec_t.base_type == obj_t:
                node.object = AddressOfExpr(operand=node.object)
                self.inferred_types[id(node.object)] = expected_rec_t
            else:
                raise SemanticError(f"Method '{node.method}' expects receiver type '{expected_rec_t}', got '{obj_t}'", "E044")
        elif not isinstance(expected_rec_t, PointerType) and is_ptr:
            if expected_rec_t == obj_t.base_type:
                node.object = DerefExpr(operand=node.object)
                self.inferred_types[id(node.object)] = expected_rec_t
            else:
                raise SemanticError(f"Method '{node.method}' expects receiver type '{expected_rec_t}', got '{obj_t}'", "E044")
        elif expected_rec_t != obj_t:
            raise SemanticError(f"Method '{node.method}' expects receiver type '{expected_rec_t}', got '{obj_t}'", "E044")

        expected_args = sym.param_types[1:]
        if len(node.args) != len(expected_args):
            raise SemanticError(f"Method '{node.method}' expects {len(expected_args)} arguments, got {len(node.args)}", "E043")

        for i, (arg_expr, exp_t) in enumerate(zip(node.args, expected_args)):
            act_t = self.visit(arg_expr)
            lit_val = getattr(arg_expr, "value", None)
            if not can_assign(exp_t, act_t, lit_val):
                raise SemanticError(f"Method '{node.method}' argument {i + 1} expects type '{exp_t}', got '{act_t}'", "E044")

        self.inferred_types[id(node)] = sym.return_type
        return sym.return_type

    def visit_SizeofExpr(self, node: SizeofExpr) -> Type:
        target_type: Optional[Type] = None
        if node.type_name:
            target_type = self.resolve_type(node.type_name)
            if not target_type:
                raise SemanticError(f"Cannot resolve type '{node.type_name}' in sizeof", "E001")
        elif node.expr:
            if isinstance(node.expr, IdentifierExpr) and node.expr.name in self.types and not self.current_scope.resolve(node.expr.name):
                target_type = self.types[node.expr.name]
            else:
                target_type = self.visit(node.expr)
        else:
            raise SemanticError("sizeof requires either a type or an expression", "E023")

        node.computed_size = target_type.size
        self.inferred_types[id(node)] = INT_TYPE
        return INT_TYPE

    def visit_CastExpr(self, node: CastExpr) -> Type:
        src_type = self.visit(node.expr)
        target_type = self.resolve_type(node.target_type)
        if not target_type:
            raise SemanticError(f"Cannot cast to unknown type '{node.target_type}'", "E001")

        # Validate cast legality
        # 1. Identity cast
        if src_type == target_type:
            self.inferred_types[id(node)] = target_type
            return target_type

        # 2. Numeric to Numeric (int, long, short, byte, float, double, char, bool)
        is_src_num = getattr(src_type, "is_numeric", False) or getattr(src_type, "is_integer", False) or getattr(src_type, "is_float", False) or src_type in (BOOL_TYPE, CHAR_TYPE)
        is_tgt_num = getattr(target_type, "is_numeric", False) or getattr(target_type, "is_integer", False) or getattr(target_type, "is_float", False) or target_type in (BOOL_TYPE, CHAR_TYPE)

        if is_src_num and is_tgt_num:
            self.inferred_types[id(node)] = target_type
            return target_type

        # 3. Pointer to Pointer (*T to *U, including *void)
        if isinstance(src_type, PointerType) and isinstance(target_type, PointerType):
            self.inferred_types[id(node)] = target_type
            return target_type

        # 4. Null to Pointer
        if src_type == NULL_TYPE and isinstance(target_type, PointerType):
            self.inferred_types[id(node)] = target_type
            return target_type

        # 5. Pointer to Integer (e.g. *void as long) or Integer to Pointer (e.g. long as *int)
        if isinstance(src_type, PointerType) and (target_type.is_integer or target_type in (LONG_TYPE, INT_TYPE)):
            self.inferred_types[id(node)] = target_type
            return target_type
        if (src_type.is_integer or src_type in (LONG_TYPE, INT_TYPE)) and isinstance(target_type, PointerType):
            self.inferred_types[id(node)] = target_type
            return target_type

        # 6. String to Pointer (*void, *char) or Pointer (*void, *char) to String
        if src_type == STRING_TYPE and isinstance(target_type, PointerType):
            self.inferred_types[id(node)] = target_type
            return target_type
        if isinstance(src_type, PointerType) and target_type == STRING_TYPE:
            self.inferred_types[id(node)] = target_type
            return target_type

        raise SemanticError(f"Invalid type cast from '{src_type}' to '{target_type}'", "E003")

