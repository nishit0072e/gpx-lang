"""
Monomorphization Engine for the GPX Compiler.
Performs compile-time template instantiation for Generic Functions, Generic Structs,
and Generic Receiver Methods, producing specialized, zero-overhead concrete AST nodes.
"""

import copy
import re
from typing import List, Dict, Set, Tuple, Optional, Any

from compiler.ast_nodes import (
    ASTNode, Program, Stmt, Expr,
    StructDecl, StructField, UnionDecl, FunctionDecl, Param,
    VarDecl, ConstDecl, Block, ReturnStmt, IfStmt, WhileStmt, DoWhileStmt,
    ForStmt, ForEachStmt, RepeatStmt, ExprStmt, AssignStmt, MemberAssignStmt,
    DerefAssignStmt, IndirectMemberAssignStmt, IndexAssignStmt, SwitchStmt,
    CallExpr, MethodCallExpr, StructInitExpr, MemberAccessExpr, IndirectMemberAccessExpr,
    ScopeAccessExpr, CastExpr, SizeofExpr, IndexExpr, ArrayLiteralExpr,
    ArrayRepeatInitExpr, BinaryOp, UnaryOp, AddressOfExpr, DerefExpr,
    IntegerLiteral, FloatLiteral, CharLiteral, BooleanLiteral, StringLiteral, IdentifierExpr
)


def split_type_args(s: str) -> List[str]:
    """Splits a comma-separated list of types while respecting nested '<...>' brackets."""
    args: List[str] = []
    current: List[str] = []
    depth = 0
    for ch in s:
        if ch == "<":
            depth += 1
            current.append(ch)
        elif ch == ">":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            args.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        args.append("".join(current).strip())
    return [a for a in args if a]


def sanitize_type_str(t: str) -> str:
    """Converts a type name into a C/RISC-V/WASM identifier-safe string."""
    t = t.strip()
    if "<" in t and t.endswith(">"):
        base = t[:t.index("<")].strip()
        inner = t[t.index("<") + 1 : -1]
        args = split_type_args(inner)
        return mangle_name(base, args)
    return (
        t.replace(" ", "")
        .replace("*", "ptr_")
        .replace("[", "arr_")
        .replace(";", "_")
        .replace("]", "")
        .replace("::", "_")
        .replace(".", "_")
    )


def mangle_name(base: str, type_args: List[str]) -> str:
    """Generates a unique specialized symbol name (e.g. Pair__int__string)."""
    clean_args = [sanitize_type_str(a) for a in type_args]
    return f"{base}__{'__'.join(clean_args)}"


class Monomorphizer:
    def __init__(self):
        self.generic_structs: Dict[str, StructDecl] = {}
        self.generic_functions: Dict[str, FunctionDecl] = {}
        self.generic_methods: Dict[str, List[FunctionDecl]] = {}
        self.specialized_structs: Dict[Tuple[str, Tuple[str, ...]], str] = {}
        self.specialized_funcs: Dict[Tuple[str, Tuple[str, ...]], str] = {}
        self.generated_structs: List[StructDecl] = []
        self.generated_funcs: List[FunctionDecl] = []
        self.known_concrete_structs: Set[str] = set()

    def monomorphize(self, program: Program) -> Program:
        """Main entry point: monomorphizes all generics in the program AST."""
        non_generic_decls: List[Stmt] = []

        # 1. Register all declarations and separate generic templates
        for decl in program.declarations:
            if isinstance(decl, StructDecl):
                if decl.type_params and len(decl.type_params) > 0:
                    self.generic_structs[decl.name] = decl
                else:
                    self.known_concrete_structs.add(decl.name)
                    non_generic_decls.append(decl)
            elif isinstance(decl, FunctionDecl):
                if decl.receiver is not None and ("<" in decl.receiver.type_name or (decl.type_params and len(decl.type_params) > 0)):
                    base = decl.receiver.type_name.lstrip("*").split("<")[0]
                    if base not in self.generic_methods:
                        self.generic_methods[base] = []
                    self.generic_methods[base].append(decl)
                elif decl.type_params and len(decl.type_params) > 0:
                    self.generic_functions[decl.name] = decl
                else:
                    non_generic_decls.append(decl)
            else:
                non_generic_decls.append(decl)

        # If there are no generic definitions, return unmodified program
        if not self.generic_structs and not self.generic_functions and not self.generic_methods:
            return program

        # 2. Fixpoint iteration: discover and instantiate all generic usages
        all_work_decls = list(non_generic_decls)
        while True:
            initial_struct_count = len(self.generated_structs)
            initial_func_count = len(self.generated_funcs)

            for decl in list(all_work_decls):
                self._discover_specializations(decl)

            new_decls = (
                self.generated_structs[initial_struct_count:]
                + self.generated_funcs[initial_func_count:]
            )
            if not new_decls:
                break
            all_work_decls.extend(new_decls)

        # 3. Rewrite pass: replace generic call expressions, struct inits, and type annotations
        rewritten_decls = [self._rewrite_node(d) for d in non_generic_decls]
        rewritten_generated_structs = [self._rewrite_node(s) for s in self.generated_structs]
        rewritten_generated_funcs = [self._rewrite_node(f) for f in self.generated_funcs]

        # Monomorphized concrete program: specialized structs first, then specialized functions, then user decls
        final_decls = rewritten_generated_structs + rewritten_generated_funcs + rewritten_decls
        return Program(declarations=final_decls)

    def _substitute_type_str(self, type_str: str, type_map: Dict[str, str]) -> str:
        if not type_str:
            return type_str
        type_str = type_str.strip()
        if type_str in type_map:
            return type_map[type_str]

        # Pointers
        if type_str.startswith("*"):
            return "*" + self._substitute_type_str(type_str[1:], type_map)

        # Arrays [T; N]
        if type_str.startswith("[") and "]" in type_str:
            inner = type_str[1:-1]
            if ";" in inner:
                elem_t, sz = inner.split(";", 1)
                return f"[{self._substitute_type_str(elem_t.strip(), type_map)}; {sz.strip()}]"

        # Generics: Foo<A, B>
        if "<" in type_str and type_str.endswith(">"):
            base = type_str[:type_str.index("<")].strip()
            args_str = type_str[type_str.index("<") + 1 : -1]
            args = split_type_args(args_str)
            sub_args = [self._substitute_type_str(a, type_map) for a in args]
            # Automatically specialize if it's a known generic struct
            if base in self.generic_structs:
                mangled = self._specialize_struct(base, sub_args)
                return mangled
            return f"{base}<{', '.join(sub_args)}>"

        # Whole-word identifier replacement
        for k, v in type_map.items():
            type_str = re.sub(r"\b" + re.escape(k) + r"\b", v, type_str)
        return type_str

    def _specialize_struct(self, base_name: str, type_args: List[str]) -> str:
        key = (base_name, tuple(type_args))
        if key in self.specialized_structs:
            return self.specialized_structs[key]

        if base_name not in self.generic_structs:
            return mangle_name(base_name, type_args)

        template = self.generic_structs[base_name]
        type_map = dict(zip(template.type_params or [], type_args))
        mangled_name = mangle_name(base_name, type_args)
        self.specialized_structs[key] = mangled_name
        self.known_concrete_structs.add(mangled_name)

        concrete_fields: List[StructField] = []
        for f in template.fields:
            c_type = self._substitute_type_str(f.type_name, type_map)
            concrete_fields.append(StructField(name=f.name, type_name=c_type))

        spec_struct = StructDecl(name=mangled_name, fields=concrete_fields, type_params=None)
        self.generated_structs.append(spec_struct)

        # Also specialize any attached generic receiver methods
        if base_name in self.generic_methods:
            for method in self.generic_methods[base_name]:
                self._specialize_method(method, base_name, type_args, mangled_name, type_map)

        return mangled_name

    def _specialize_method(self, method: FunctionDecl, base_name: str, type_args: List[str], mangled_struct_name: str, struct_type_map: Dict[str, str]):
        prefix = f"{base_name}_"
        if method.name.startswith(prefix):
            method_short_name = method.name[len(prefix):]
        else:
            method_short_name = method.name
        mangled_fn_name = f"{mangled_struct_name}_{method_short_name}"

        # Combine struct type map with any method-level type params
        type_map = dict(struct_type_map)
        cloned_body = copy.deepcopy(method.body)

        # Receiver
        is_ptr = method.receiver.type_name.startswith("*") if method.receiver else False
        rec_type = f"*{mangled_struct_name}" if is_ptr else mangled_struct_name
        new_receiver = Param(name=method.receiver.name, type_name=rec_type) if method.receiver else None

        new_params: List[Param] = []
        if new_receiver:
            new_params.append(new_receiver)

        for p in method.params[1 if method.receiver else 0:]:
            p_type = self._substitute_type_str(p.type_name, type_map)
            new_params.append(Param(name=p.name, type_name=p_type))

        ret_type = self._substitute_type_str(method.return_type, type_map)

        # Substitute inside the body statements
        sub_body = self._substitute_in_ast(cloned_body, type_map)

        spec_fn = FunctionDecl(
            name=mangled_fn_name,
            params=new_params,
            return_type=ret_type,
            body=sub_body,
            receiver=new_receiver,
            type_params=None
        )
        self.generated_funcs.append(spec_fn)

    def _specialize_function(self, func_name: str, type_args: List[str]) -> str:
        key = (func_name, tuple(type_args))
        if key in self.specialized_funcs:
            return self.specialized_funcs[key]

        if func_name not in self.generic_functions:
            return mangle_name(func_name, type_args)

        template = self.generic_functions[func_name]
        type_map = dict(zip(template.type_params or [], type_args))
        mangled_name = mangle_name(func_name, type_args)
        self.specialized_funcs[key] = mangled_name

        cloned_body = copy.deepcopy(template.body)
        new_params = [
            Param(name=p.name, type_name=self._substitute_type_str(p.type_name, type_map))
            for p in template.params
        ]
        ret_type = self._substitute_type_str(template.return_type, type_map)
        sub_body = self._substitute_in_ast(cloned_body, type_map)

        spec_fn = FunctionDecl(
            name=mangled_name,
            params=new_params,
            return_type=ret_type,
            body=sub_body,
            receiver=None,
            type_params=None
        )
        self.generated_funcs.append(spec_fn)
        return mangled_name

    def _substitute_in_ast(self, node: Any, type_map: Dict[str, str]) -> Any:
        if node is None:
            return None
        if isinstance(node, (int, float, str, bool)):
            return node
        if isinstance(node, list):
            return [self._substitute_in_ast(item, type_map) for item in node]

        if isinstance(node, VarDecl):
            if node.type_annotation:
                node.type_annotation = self._substitute_type_str(node.type_annotation, type_map)
            node.initializer = self._substitute_in_ast(node.initializer, type_map)
            return node

        if isinstance(node, CastExpr):
            node.target_type = self._substitute_type_str(node.target_type, type_map)
            node.expr = self._substitute_in_ast(node.expr, type_map)
            return node

        if isinstance(node, SizeofExpr):
            if node.type_name:
                node.type_name = self._substitute_type_str(node.type_name, type_map)
            node.expr = self._substitute_in_ast(node.expr, type_map)
            return node

        if isinstance(node, StructInitExpr):
            if node.type_args:
                sub_args = [self._substitute_type_str(a, type_map) for a in node.type_args]
                node.struct_name = self._specialize_struct(node.struct_name, sub_args)
                node.type_args = None
            elif "<" in node.struct_name:
                base = node.struct_name[:node.struct_name.index("<")].strip()
                args_str = node.struct_name[node.struct_name.index("<") + 1 : -1]
                sub_args = [self._substitute_type_str(a, type_map) for a in split_type_args(args_str)]
                node.struct_name = self._specialize_struct(base, sub_args)
            node.field_inits = [(k, self._substitute_in_ast(v, type_map)) for k, v in node.field_inits]
            return node

        if isinstance(node, CallExpr):
            if node.type_args:
                sub_args = [self._substitute_type_str(a, type_map) for a in node.type_args]
                if node.callee in self.generic_functions:
                    node.callee = self._specialize_function(node.callee, sub_args)
                    node.type_args = None
            node.args = [self._substitute_in_ast(a, type_map) for a in node.args]
            return node

        # Recurse over dataclass fields
        if hasattr(node, "__dataclass_fields__"):
            for f in node.__dataclass_fields__:
                val = getattr(node, f)
                setattr(node, f, self._substitute_in_ast(val, type_map))
        return node

    def _discover_specializations(self, node: Any, var_types: Optional[Dict[str, str]] = None):
        if var_types is None:
            var_types = {}

        if node is None or isinstance(node, (int, float, str, bool)):
            return
        if isinstance(node, list):
            for item in node:
                self._discover_specializations(item, var_types)
            return

        if isinstance(node, FunctionDecl):
            fn_vars = dict(var_types)
            for p in node.params:
                fn_vars[p.name] = p.type_name
            self._discover_specializations(node.body, fn_vars)
            return

        if isinstance(node, VarDecl):
            if node.type_annotation and "<" in node.type_annotation:
                base = node.type_annotation.lstrip("*").split("<")[0].strip()
                if base in self.generic_structs:
                    args_str = node.type_annotation[node.type_annotation.index("<") + 1 : node.type_annotation.rindex(">")]
                    args = split_type_args(args_str)
                    mangled = self._specialize_struct(base, args)
                    var_types[node.name] = mangled
            elif node.type_annotation:
                var_types[node.name] = node.type_annotation
            elif isinstance(node.initializer, IntegerLiteral):
                var_types[node.name] = "int"
            elif isinstance(node.initializer, FloatLiteral):
                var_types[node.name] = "double"
            elif isinstance(node.initializer, StringLiteral):
                var_types[node.name] = "string"
            elif isinstance(node.initializer, BooleanLiteral):
                var_types[node.name] = "bool"
            elif isinstance(node.initializer, StructInitExpr):
                if node.initializer.type_args:
                    mangled = self._specialize_struct(node.initializer.struct_name, node.initializer.type_args)
                    var_types[node.name] = mangled
                else:
                    var_types[node.name] = node.initializer.struct_name

            self._discover_specializations(node.initializer, var_types)
            return

        if isinstance(node, StructInitExpr):
            if node.type_args:
                self._specialize_struct(node.struct_name, node.type_args)
            elif "<" in node.struct_name:
                base = node.struct_name[:node.struct_name.index("<")].strip()
                args_str = node.struct_name[node.struct_name.index("<") + 1 : node.struct_name.rindex(">")]
                args = split_type_args(args_str)
                self._specialize_struct(base, args)
            for _, val in node.field_inits:
                self._discover_specializations(val, var_types)
            return

        if isinstance(node, CallExpr):
            if node.type_args and node.callee in self.generic_functions:
                self._specialize_function(node.callee, node.type_args)
            elif not node.type_args and node.callee in self.generic_functions:
                # Type argument inference from parameters
                template = self.generic_functions[node.callee]
                inferred: Dict[str, str] = {}
                for idx, p in enumerate(template.params):
                    if idx < len(node.args):
                        arg = node.args[idx]
                        t = None
                        if isinstance(arg, IntegerLiteral):
                            t = "int"
                        elif isinstance(arg, FloatLiteral):
                            t = "double"
                        elif isinstance(arg, StringLiteral):
                            t = "string"
                        elif isinstance(arg, BooleanLiteral):
                            t = "bool"
                        elif isinstance(arg, StructInitExpr):
                            t = arg.struct_name
                        elif isinstance(arg, IdentifierExpr) and arg.name in var_types:
                            t = var_types[arg.name]
                        if t and p.type_name in (template.type_params or []):
                            inferred[p.type_name] = t
                if len(inferred) == len(template.type_params or []):
                    t_args = [inferred[tp] for tp in (template.type_params or [])]
                    node.type_args = t_args
                    self._specialize_function(node.callee, t_args)

            for a in node.args:
                self._discover_specializations(a, var_types)
            return

        if hasattr(node, "__dataclass_fields__"):
            for f in node.__dataclass_fields__:
                self._discover_specializations(getattr(node, f), var_types)

    def _rewrite_node(self, node: Any) -> Any:
        if node is None or isinstance(node, (int, float, str, bool)):
            return node
        if isinstance(node, list):
            return [self._rewrite_node(item) for item in node]

        if isinstance(node, VarDecl):
            if node.type_annotation and "<" in node.type_annotation:
                is_ptr = node.type_annotation.startswith("*")
                base = node.type_annotation.lstrip("*").split("<")[0].strip()
                if base in self.generic_structs:
                    args_str = node.type_annotation[node.type_annotation.index("<") + 1 : node.type_annotation.rindex(">")]
                    args = split_type_args(args_str)
                    mangled = self._specialize_struct(base, args)
                    node.type_annotation = f"*{mangled}" if is_ptr else mangled
            node.initializer = self._rewrite_node(node.initializer)
            return node

        if isinstance(node, Param):
            if "<" in node.type_name:
                is_ptr = node.type_name.startswith("*")
                base = node.type_name.lstrip("*").split("<")[0].strip()
                if base in self.generic_structs:
                    args_str = node.type_name[node.type_name.index("<") + 1 : node.type_name.rindex(">")]
                    args = split_type_args(args_str)
                    mangled = self._specialize_struct(base, args)
                    node.type_name = f"*{mangled}" if is_ptr else mangled
            return node

        if isinstance(node, StructInitExpr):
            if node.type_args:
                node.struct_name = self._specialize_struct(node.struct_name, node.type_args)
                node.type_args = None
            elif "<" in node.struct_name:
                base = node.struct_name[:node.struct_name.index("<")].strip()
                args_str = node.struct_name[node.struct_name.index("<") + 1 : node.struct_name.rindex(">")]
                args = split_type_args(args_str)
                node.struct_name = self._specialize_struct(base, args)
            node.field_inits = [(k, self._rewrite_node(v)) for k, v in node.field_inits]
            return node

        if isinstance(node, CallExpr):
            if node.type_args and node.callee in self.generic_functions:
                node.callee = self._specialize_function(node.callee, node.type_args)
                node.type_args = None
            node.args = [self._rewrite_node(a) for a in node.args]
            return node

        if isinstance(node, MethodCallExpr):
            node.object = self._rewrite_node(node.object)
            node.args = [self._rewrite_node(a) for a in node.args]
            return node

        if hasattr(node, "__dataclass_fields__"):
            for f in node.__dataclass_fields__:
                val = getattr(node, f)
                setattr(node, f, self._rewrite_node(val))
        return node
