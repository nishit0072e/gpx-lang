"""
GPX Module Resolution, Namespacing, and Multi-File Linking System.
Provides modern, robust module importing with zero-overhead C and TAC compilation.
Supports:
  - import "module.gpx" as alias;
  - import <module.gpx> as alias;
  - import { sym1, sym2 as alias2 } from "module.gpx";
  - from "module.gpx" import sym1, sym2;
  - import "module.gpx";
"""

import sys
import re
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple, Any

from compiler.tokens import Token, TokenType
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError
from compiler.ast_nodes import (
    Program, Stmt, Expr, ASTNode, Param,
    VarDecl, ConstDecl, FunctionDecl, StructDecl, UnionDecl, EnumDecl,
    ImportDecl, ImportSymbol, Block, IfStmt, WhileStmt, DoWhileStmt,
    ForStmt, ForEachStmt, RepeatStmt, ReturnStmt, AssignStmt,
    MemberAssignStmt, DerefAssignStmt, IndirectMemberAssignStmt, IndexAssignStmt,
    ExprStmt, SwitchStmt, CaseClause, BinaryOp, UnaryOp,
    IntegerLiteral, FloatLiteral, CharLiteral, BooleanLiteral, StringLiteral,
    IdentifierExpr, CallExpr, MethodCallExpr, MemberAccessExpr,
    IndirectMemberAccessExpr, StructInitExpr, ScopeAccessExpr,
    IndexExpr, ArrayLiteralExpr, ArrayRepeatInitExpr, SizeofExpr, CastExpr,
    NullLiteral, AddressOfExpr, DerefExpr, BreakStmt, ContinueStmt
)
from compiler.preprocessor import Preprocessor, PreprocessorError


class ModuleError(Exception):
    def __init__(self, message: str, file: Optional[str] = None, line: Optional[int] = None):
        loc = f"{file}:{line}: " if (file and line) else (f"{file}: " if file else "")
        super().__init__(f"Module Error: {loc}{message}")
        self.message = message
        self.file = file
        self.line = line


class ModuleInfo:
    def __init__(self, file_path: Path, canonical_name: str, mangled_prefix: str, ast: Program):
        self.file_path = file_path
        self.canonical_name = canonical_name
        self.mangled_prefix = mangled_prefix
        self.ast = ast
        self.exports: Dict[str, str] = {}         # original_name -> mangled_name
        self.type_exports: Dict[str, str] = {}    # struct/union/enum name -> mangled_name
        self.methods: Dict[str, str] = {}         # method_name -> mangled_fn_name


def _clean_identifier(s: str) -> str:
    """Create a safe identifier prefix from a file path or module name."""
    clean = re.sub(r'[^a-zA-Z0-9_]', '_', s)
    clean = re.sub(r'_+', '_', clean).strip('_')
    if not clean or clean[0].isdigit():
        clean = "m_" + clean
    return clean


class ModuleManager:
    def __init__(self, search_paths: Optional[List[Path]] = None):
        self.search_paths: List[Path] = []
        if search_paths:
            for p in search_paths:
                self.search_paths.append(Path(p).resolve())

        pkg_root = Path(__file__).resolve().parent
        repo_root = pkg_root.parent
        exe_dir = Path(sys.executable).resolve().parent
        default_includes = [
            pkg_root / "include",
            repo_root / "include",
            repo_root / "lib",
            exe_dir / "include",
            exe_dir / "lib",
            Path.cwd() / "include",
            Path.cwd() / "lib",
            Path.cwd(),
        ]
        for inc in default_includes:
            if inc.exists() and inc not in self.search_paths:
                self.search_paths.append(inc)

        self.loaded_modules: Dict[Path, ModuleInfo] = {}
        self.active_stack: List[Path] = []

    def resolve_path(self, target: str, is_system: bool, current_dir: Optional[Path]) -> Optional[Path]:
        """Resolves module path against current_dir and standard search paths."""
        candidates = [target]
        if not target.endswith(".gpx"):
            candidates.append(f"{target}.gpx")

        # 1. Non-system import: check current directory first
        if not is_system and current_dir:
            for cand in candidates:
                p = (current_dir / cand).resolve()
                if p.is_file():
                    return p

        # 2. Check search paths
        for sp in self.search_paths:
            for cand in candidates:
                p = (sp / cand).resolve()
                if p.is_file():
                    return p

        # 3. Fallback: check current directory even if written with <...>
        if current_dir:
            for cand in candidates:
                p = (current_dir / cand).resolve()
                if p.is_file():
                    return p

        return None

    def load_module(self, path: Path) -> ModuleInfo:
        """Loads, parses, recursively resolves imports, and mangles a module's AST."""
        canonical_path = path.resolve()
        if canonical_path in self.loaded_modules:
            return self.loaded_modules[canonical_path]

        if canonical_path in self.active_stack:
            cycle = [p.name for p in self.active_stack] + [canonical_path.name]
            raise ModuleError(
                f"Circular module dependency detected: {' -> '.join(cycle)}",
                file=str(canonical_path)
            )

        self.active_stack.append(canonical_path)
        try:
            raw_code = canonical_path.read_text(encoding="utf-8")
        except Exception as e:
            self.active_stack.pop()
            raise ModuleError(f"Failed to read module file: {e}", file=str(canonical_path))

        # 1. Preprocess module (handles any #include inside it)
        preproc = Preprocessor(search_paths=self.search_paths)
        try:
            preprocessed_code = preproc.process(raw_code, source_file=canonical_path)
        except PreprocessorError as e:
            self.active_stack.pop()
            raise ModuleError(f"Preprocessor error inside module: {e}", file=str(canonical_path))

        # 2. Tokenize & Parse module
        try:
            tokens = Lexer(preprocessed_code).tokenize()
            mod_ast = Parser(tokens).parse()
        except (LexerError, ParserError) as e:
            self.active_stack.pop()
            raise ModuleError(f"Syntax error inside module: {e}", file=str(canonical_path))

        # 3. Recursively resolve any imports inside this module first
        linked_mod_ast = self.link(mod_ast, source_file=canonical_path)

        # 4. Generate unique mangled prefix for this module
        mod_basename = canonical_path.stem
        clean_name = _clean_identifier(mod_basename)
        mangled_prefix = f"{clean_name}__"

        # 5. Mangle declarations and internal references within this module
        mod_info = self._mangle_module(linked_mod_ast, canonical_path, clean_name, mangled_prefix)
        self.loaded_modules[canonical_path] = mod_info

        self.active_stack.pop()
        return mod_info

    def _mangle_module(self, ast: Program, file_path: Path, clean_name: str, prefix: str) -> ModuleInfo:
        mod_info = ModuleInfo(file_path, clean_name, prefix, ast)

        symbol_map: Dict[str, str] = {}
        type_map: Dict[str, str] = {}

        # First pass: collect all top-level symbols and define their mangled names
        for decl in ast.declarations:
            if isinstance(decl, FunctionDecl):
                if decl.receiver is None:
                    mangled = f"{prefix}{decl.name}"
                    symbol_map[decl.name] = mangled
                    mod_info.exports[decl.name] = mangled
                else:
                    # Receiver method: receiver type might be mangled later
                    rec_base = decl.receiver.type_name.lstrip("*")
                    method_name = decl.name
                    # We will register it under method dispatch
                    mod_info.methods[method_name] = f"{prefix}{decl.name}"
            elif isinstance(decl, StructDecl):
                mangled = f"{prefix}{decl.name}"
                type_map[decl.name] = mangled
                mod_info.type_exports[decl.name] = mangled
            elif isinstance(decl, UnionDecl):
                mangled = f"{prefix}{decl.name}"
                type_map[decl.name] = mangled
                mod_info.type_exports[decl.name] = mangled
            elif isinstance(decl, EnumDecl):
                mangled = f"{prefix}{decl.name}"
                type_map[decl.name] = mangled
                mod_info.type_exports[decl.name] = mangled
                for variant in decl.variants:
                    # Allow accessing EnumName::Variant
                    symbol_map[f"{decl.name}::{variant.name}"] = f"{mangled}::{variant.name}"
            elif isinstance(decl, VarDecl):
                mangled = f"{prefix}{decl.name}"
                symbol_map[decl.name] = mangled
                mod_info.exports[decl.name] = mangled
            elif isinstance(decl, ConstDecl):
                mangled = f"{prefix}{decl.name}"
                symbol_map[decl.name] = mangled
                mod_info.exports[decl.name] = mangled

        # Second pass: rewrite all declarations and bodies with mangled names
        rewriter = _ASTModuleRewriter(symbol_map, type_map, prefix)
        mangled_decls: List[Stmt] = []
        for decl in ast.declarations:
            if isinstance(decl, ImportDecl):
                continue
            mangled_decls.append(rewriter.rewrite_stmt(decl))

        mod_info.ast = Program(declarations=mangled_decls)
        return mod_info

    def link(self, main_ast: Program, source_file: Optional[Path] = None) -> Program:
        """
        Links all ImportDecls in main_ast:
        Resolves imported modules, rewrites namespaced/selective usages,
        and prepends module declarations so the resulting Program is completely self-contained.
        """
        curr_dir = source_file.parent if source_file else Path.cwd()

        # Check if there are any import declarations
        import_decls: List[ImportDecl] = [d for d in main_ast.declarations if isinstance(d, ImportDecl)]
        if not import_decls:
            return main_ast

        modules_to_include: List[ModuleInfo] = []
        included_paths: Set[Path] = set()

        namespace_map: Dict[str, Dict[str, str]] = {}      # alias -> { symbol -> mangled_name }
        namespace_types: Dict[str, Dict[str, str]] = {}    # alias -> { type -> mangled_type }
        direct_symbol_map: Dict[str, str] = {}              # direct imported symbol -> mangled_name
        direct_type_map: Dict[str, str] = {}                # direct imported type -> mangled_type

        for imp in import_decls:
            resolved = self.resolve_path(imp.path, imp.is_system, curr_dir)
            if not resolved:
                searched = [str(curr_dir)] + [str(p) for p in self.search_paths]
                raise ModuleError(
                    f"Cannot find imported module '{imp.path}'. Searched paths:\n" +
                    "\n".join(f"  - {p}" for p in searched),
                    file=str(source_file) if source_file else None
                )

            mod_info = self.load_module(resolved)
            if resolved not in included_paths:
                included_paths.add(resolved)
                modules_to_include.append(mod_info)

            # Determine alias or selective imports
            if imp.symbols:
                # Selective import: import { a, b as c } from "mod";
                for sym in imp.symbols:
                    target_name = sym.alias or sym.name
                    if sym.name in mod_info.exports:
                        direct_symbol_map[target_name] = mod_info.exports[sym.name]
                    elif sym.name in mod_info.type_exports:
                        direct_type_map[target_name] = mod_info.type_exports[sym.name]
                    elif sym.name in mod_info.methods:
                        direct_symbol_map[target_name] = mod_info.methods[sym.name]
                    else:
                        raise ModuleError(
                            f"Module '{resolved.name}' has no exported symbol '{sym.name}'. Available exports: " +
                            f"{list(mod_info.exports.keys()) + list(mod_info.type_exports.keys())}",
                            file=str(source_file) if source_file else None
                        )
            elif imp.alias:
                # Namespaced import: import "mod" as alias;
                alias = imp.alias
                if alias not in namespace_map:
                    namespace_map[alias] = {}
                    namespace_types[alias] = {}
                namespace_map[alias].update(mod_info.exports)
                namespace_map[alias].update(mod_info.methods)
                namespace_types[alias].update(mod_info.type_exports)
            else:
                # Bare import: import "mod.gpx";
                # Exposes all exports directly into scope
                direct_symbol_map.update(mod_info.exports)
                direct_symbol_map.update(mod_info.methods)
                direct_type_map.update(mod_info.type_exports)
                # Also allow accessing by clean module name e.g. mod_name.func()
                alias = mod_info.canonical_name
                if alias not in namespace_map:
                    namespace_map[alias] = {}
                    namespace_types[alias] = {}
                namespace_map[alias].update(mod_info.exports)
                namespace_map[alias].update(mod_info.methods)
                namespace_types[alias].update(mod_info.type_exports)

        # Rewrite main_ast to resolve namespaced references and selective symbols
        main_rewriter = _MainScopeRewriter(namespace_map, namespace_types, direct_symbol_map, direct_type_map)
        rewritten_decls: List[Stmt] = []
        for decl in main_ast.declarations:
            if isinstance(decl, ImportDecl):
                continue
            rewritten_decls.append(main_rewriter.rewrite_stmt(decl))

        # Prepend imported module declarations
        final_decls: List[Stmt] = []
        for mod in modules_to_include:
            for decl in mod.ast.declarations:
                final_decls.append(decl)
        for decl in rewritten_decls:
            final_decls.append(decl)

        return Program(declarations=final_decls)


class _ASTModuleRewriter:
    """Internal rewriter to namespace declarations and references within an imported module."""
    def __init__(self, symbol_map: Dict[str, str], type_map: Dict[str, str], prefix: str):
        self.symbol_map = symbol_map
        self.type_map = type_map
        self.prefix = prefix

    def _map_type(self, t: Optional[str]) -> Optional[str]:
        if not t:
            return None
        ptr_count = 0
        while t.startswith("*"):
            ptr_count += 1
            t = t[1:]
        base = self.type_map.get(t, t)
        return ("*" * ptr_count) + base

    def rewrite_stmt(self, stmt: Stmt) -> Stmt:
        if isinstance(stmt, FunctionDecl):
            mangled_name = self.symbol_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            rec = None
            if stmt.receiver:
                rec_type = self._map_type(stmt.receiver.type_name)
                rec = Param(name=stmt.receiver.name, type_name=rec_type)
            params = [Param(name=p.name, type_name=self._map_type(p.type_name)) for p in stmt.params]
            ret = self._map_type(stmt.return_type)
            body = self.rewrite_block(stmt.body) if stmt.body else None
            return FunctionDecl(name=mangled_name, params=params, return_type=ret, body=body, receiver=rec)

        elif isinstance(stmt, StructDecl):
            mangled_name = self.type_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            fields = []
            for f in stmt.fields:
                fields.append(f.__class__(name=f.name, type_name=self._map_type(f.type_name)))
            return StructDecl(name=mangled_name, fields=fields)

        elif isinstance(stmt, UnionDecl):
            mangled_name = self.type_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            fields = []
            for f in stmt.fields:
                fields.append(f.__class__(name=f.name, type_name=self._map_type(f.type_name)))
            return UnionDecl(name=mangled_name, fields=fields)

        elif isinstance(stmt, EnumDecl):
            mangled_name = self.type_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            return EnumDecl(name=mangled_name, variants=stmt.variants)

        elif isinstance(stmt, VarDecl):
            mangled_name = self.symbol_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            t = self._map_type(stmt.type_annotation)
            init = self.rewrite_expr(stmt.initializer) if stmt.initializer else None
            return VarDecl(name=mangled_name, type_annotation=t, initializer=init)

        elif isinstance(stmt, ConstDecl):
            mangled_name = self.symbol_map.get(stmt.name, f"{self.prefix}{stmt.name}")
            t = self._map_type(stmt.type_name)
            val = self.rewrite_expr(stmt.initializer)
            return ConstDecl(name=mangled_name, type_name=t, initializer=val)

        elif isinstance(stmt, Block):
            return self.rewrite_block(stmt)

        elif isinstance(stmt, IfStmt):
            cond = self.rewrite_expr(stmt.condition)
            then_b = self.rewrite_stmt(stmt.then_branch)
            else_b = self.rewrite_stmt(stmt.else_branch) if stmt.else_branch else None
            return IfStmt(condition=cond, then_branch=then_b, else_branch=else_b)

        elif isinstance(stmt, WhileStmt):
            cond = self.rewrite_expr(stmt.condition)
            body = self.rewrite_block(stmt.body)
            return WhileStmt(condition=cond, body=body)

        elif isinstance(stmt, DoWhileStmt):
            body = self.rewrite_block(stmt.body)
            cond = self.rewrite_expr(stmt.condition)
            return DoWhileStmt(body=body, condition=cond)

        elif isinstance(stmt, RepeatStmt):
            count = self.rewrite_expr(stmt.count)
            body = self.rewrite_block(stmt.body)
            return RepeatStmt(count=count, body=body)

        elif isinstance(stmt, ForStmt):
            init = self.rewrite_stmt(stmt.init) if stmt.init else None
            cond = self.rewrite_expr(stmt.condition) if stmt.condition else None
            step = self.rewrite_stmt(stmt.step) if stmt.step else None
            body = self.rewrite_block(stmt.body)
            return ForStmt(init=init, condition=cond, step=step, body=body)

        elif isinstance(stmt, ReturnStmt):
            val = self.rewrite_expr(stmt.value) if stmt.value else None
            return ReturnStmt(value=val)

        elif isinstance(stmt, AssignStmt):
            name = self.symbol_map.get(stmt.name, stmt.name)
            val = self.rewrite_expr(stmt.value)
            return AssignStmt(name=name, value=val)

        elif isinstance(stmt, MemberAssignStmt):
            obj = self.symbol_map.get(stmt.object_name, stmt.object_name)
            val = self.rewrite_expr(stmt.value)
            return MemberAssignStmt(object_name=obj, member=stmt.member, value=val)

        elif isinstance(stmt, DerefAssignStmt):
            ptr = self.rewrite_expr(stmt.pointer)
            val = self.rewrite_expr(stmt.value)
            return DerefAssignStmt(pointer=ptr, value=val)

        elif isinstance(stmt, IndirectMemberAssignStmt):
            obj = self.symbol_map.get(stmt.object_name, stmt.object_name)
            val = self.rewrite_expr(stmt.value)
            return IndirectMemberAssignStmt(object_name=obj, member=stmt.member, value=val)

        elif isinstance(stmt, IndexAssignStmt):
            arr = self.rewrite_expr(stmt.array)
            idx = self.rewrite_expr(stmt.index)
            val = self.rewrite_expr(stmt.value)
            return IndexAssignStmt(array=arr, index=idx, value=val)

        elif isinstance(stmt, ExprStmt):
            return ExprStmt(expr=self.rewrite_expr(stmt.expr))

        elif isinstance(stmt, SwitchStmt):
            expr = self.rewrite_expr(stmt.expr)
            cases = []
            for c in stmt.cases:
                vals = [self.rewrite_expr(v) for v in c.values]
                stmts = [self.rewrite_stmt(s) for s in c.body]
                cases.append(CaseClause(values=vals, body=stmts))
            d_body = [self.rewrite_stmt(s) for s in stmt.default_body] if stmt.default_body else None
            return SwitchStmt(expr=expr, cases=cases, default_body=d_body)

        return stmt

    def rewrite_block(self, block: Block) -> Block:
        return Block(statements=[self.rewrite_stmt(s) for s in block.statements])

    def rewrite_expr(self, expr: Expr) -> Expr:
        if isinstance(expr, IdentifierExpr):
            if expr.name in self.symbol_map:
                return IdentifierExpr(name=self.symbol_map[expr.name])
            return expr

        elif isinstance(expr, CallExpr):
            callee = self.symbol_map.get(expr.callee, expr.callee)
            args = [self.rewrite_expr(a) for a in expr.args]
            return CallExpr(callee=callee, args=args)

        elif isinstance(expr, MethodCallExpr):
            obj = self.rewrite_expr(expr.object)
            args = [self.rewrite_expr(a) for a in expr.args]
            return MethodCallExpr(object=obj, method=expr.method, args=args, is_indirect=expr.is_indirect)

        elif isinstance(expr, ScopeAccessExpr):
            scope = self.type_map.get(expr.scope, expr.scope)
            return ScopeAccessExpr(scope=scope, member=expr.member)

        elif isinstance(expr, MemberAccessExpr):
            obj = self.rewrite_expr(expr.object)
            return MemberAccessExpr(object=obj, member=expr.member)

        elif isinstance(expr, IndirectMemberAccessExpr):
            obj = self.rewrite_expr(expr.object)
            return IndirectMemberAccessExpr(object=obj, member=expr.member)

        elif isinstance(expr, StructInitExpr):
            s_name = self.type_map.get(expr.struct_name, expr.struct_name)
            fields = [(f_name, self.rewrite_expr(f_val)) for f_name, f_val in expr.field_inits]
            return StructInitExpr(struct_name=s_name, field_inits=fields)

        elif isinstance(expr, BinaryOp):
            return BinaryOp(left=self.rewrite_expr(expr.left), operator=expr.operator, right=self.rewrite_expr(expr.right))

        elif isinstance(expr, UnaryOp):
            return UnaryOp(operator=expr.operator, operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, AddressOfExpr):
            return AddressOfExpr(operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, DerefExpr):
            return DerefExpr(operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, IndexExpr):
            return IndexExpr(array=self.rewrite_expr(expr.array), index=self.rewrite_expr(expr.index))

        elif isinstance(expr, ArrayLiteralExpr):
            return ArrayLiteralExpr(elements=[self.rewrite_expr(e) for e in expr.elements])

        elif isinstance(expr, ArrayRepeatInitExpr):
            return ArrayRepeatInitExpr(value=self.rewrite_expr(expr.value), count=self.rewrite_expr(expr.count))

        elif isinstance(expr, CastExpr):
            t = self._map_type(expr.target_type)
            return CastExpr(expr=self.rewrite_expr(expr.expr), target_type=t)

        elif isinstance(expr, SizeofExpr):
            t = self._map_type(expr.target_type)
            return SizeofExpr(target_type=t)

        return expr


class _MainScopeRewriter:
    """Rewrites the importing program's AST to connect module namespaces and direct imports."""
    def __init__(
        self,
        namespace_map: Dict[str, Dict[str, str]],
        namespace_types: Dict[str, Dict[str, str]],
        direct_symbol_map: Dict[str, str],
        direct_type_map: Dict[str, str]
    ):
        self.namespace_map = namespace_map
        self.namespace_types = namespace_types
        self.direct_symbol_map = direct_symbol_map
        self.direct_type_map = direct_type_map

    def _map_type(self, t: Optional[str]) -> Optional[str]:
        if not t:
            return None
        ptr_count = 0
        while t.startswith("*"):
            ptr_count += 1
            t = t[1:]

        # Check namespaced type: math.Vector or math::Vector
        for ns, types in self.namespace_types.items():
            if t.startswith(f"{ns}.") or t.startswith(f"{ns}::"):
                base = t[len(ns) + 1:].lstrip(":")
                if base in types:
                    t = types[base]
                    break
        else:
            if t in self.direct_type_map:
                t = self.direct_type_map[t]

        return ("*" * ptr_count) + t

    def rewrite_stmt(self, stmt: Stmt) -> Stmt:
        if isinstance(stmt, FunctionDecl):
            rec = None
            if stmt.receiver:
                rec_type = self._map_type(stmt.receiver.type_name)
                rec = Param(name=stmt.receiver.name, type_name=rec_type)
            params = [Param(name=p.name, type_name=self._map_type(p.type_name)) for p in stmt.params]
            ret = self._map_type(stmt.return_type)
            body = self.rewrite_block(stmt.body) if stmt.body else None
            return FunctionDecl(name=stmt.name, params=params, return_type=ret, body=body, receiver=rec)

        elif isinstance(stmt, StructDecl):
            fields = [f.__class__(name=f.name, type_name=self._map_type(f.type_name)) for f in stmt.fields]
            return StructDecl(name=stmt.name, fields=fields)

        elif isinstance(stmt, UnionDecl):
            fields = [f.__class__(name=f.name, type_name=self._map_type(f.type_name)) for f in stmt.fields]
            return UnionDecl(name=stmt.name, fields=fields)

        elif isinstance(stmt, VarDecl):
            name = stmt.name
            t = self._map_type(stmt.type_annotation)
            init = self.rewrite_expr(stmt.initializer) if stmt.initializer else None
            return VarDecl(name=name, type_annotation=t, initializer=init)

        elif isinstance(stmt, ConstDecl):
            t = self._map_type(stmt.type_name)
            val = self.rewrite_expr(stmt.initializer)
            return ConstDecl(name=stmt.name, type_name=t, initializer=val)

        elif isinstance(stmt, Block):
            return self.rewrite_block(stmt)

        elif isinstance(stmt, IfStmt):
            cond = self.rewrite_expr(stmt.condition)
            then_b = self.rewrite_stmt(stmt.then_branch)
            else_b = self.rewrite_stmt(stmt.else_branch) if stmt.else_branch else None
            return IfStmt(condition=cond, then_branch=then_b, else_branch=else_b)

        elif isinstance(stmt, WhileStmt):
            cond = self.rewrite_expr(stmt.condition)
            body = self.rewrite_block(stmt.body)
            return WhileStmt(condition=cond, body=body)

        elif isinstance(stmt, DoWhileStmt):
            body = self.rewrite_block(stmt.body)
            cond = self.rewrite_expr(stmt.condition)
            return DoWhileStmt(body=body, condition=cond)

        elif isinstance(stmt, RepeatStmt):
            count = self.rewrite_expr(stmt.count)
            body = self.rewrite_block(stmt.body)
            return RepeatStmt(count=count, body=body)

        elif isinstance(stmt, ForStmt):
            init = self.rewrite_stmt(stmt.init) if stmt.init else None
            cond = self.rewrite_expr(stmt.condition) if stmt.condition else None
            step = self.rewrite_stmt(stmt.step) if stmt.step else None
            body = self.rewrite_block(stmt.body)
            return ForStmt(init=init, condition=cond, step=step, body=body)

        elif isinstance(stmt, ReturnStmt):
            val = self.rewrite_expr(stmt.value) if stmt.value else None
            return ReturnStmt(value=val)

        elif isinstance(stmt, AssignStmt):
            val = self.rewrite_expr(stmt.value)
            return AssignStmt(name=stmt.name, value=val)

        elif isinstance(stmt, MemberAssignStmt):
            val = self.rewrite_expr(stmt.value)
            return MemberAssignStmt(object_name=stmt.object_name, member=stmt.member, value=val)

        elif isinstance(stmt, DerefAssignStmt):
            ptr = self.rewrite_expr(stmt.pointer)
            val = self.rewrite_expr(stmt.value)
            return DerefAssignStmt(pointer=ptr, value=val)

        elif isinstance(stmt, IndirectMemberAssignStmt):
            obj = self.symbol_map.get(stmt.object_name, stmt.object_name)
            val = self.rewrite_expr(stmt.value)
            return IndirectMemberAssignStmt(object_name=obj, member=stmt.member, value=val)

        elif isinstance(stmt, IndexAssignStmt):
            arr = self.rewrite_expr(stmt.array)
            idx = self.rewrite_expr(stmt.index)
            val = self.rewrite_expr(stmt.value)
            return IndexAssignStmt(array=arr, index=idx, value=val)

        elif isinstance(stmt, ExprStmt):
            return ExprStmt(expr=self.rewrite_expr(stmt.expr))

        elif isinstance(stmt, SwitchStmt):
            expr = self.rewrite_expr(stmt.expr)
            cases = []
            for c in stmt.cases:
                vals = [self.rewrite_expr(v) for v in c.values]
                stmts = [self.rewrite_stmt(s) for s in c.body]
                cases.append(CaseClause(values=vals, body=stmts))
            d_body = [self.rewrite_stmt(s) for s in stmt.default_body] if stmt.default_body else None
            return SwitchStmt(expr=expr, cases=cases, default_body=d_body)

        return stmt

    def rewrite_block(self, block: Block) -> Block:
        return Block(statements=[self.rewrite_stmt(s) for s in block.statements])

    def rewrite_expr(self, expr: Expr) -> Expr:
        # 1. Namespaced method call: math.add(10, 20)
        if isinstance(expr, MethodCallExpr):
            if isinstance(expr.object, IdentifierExpr) and expr.object.name in self.namespace_map:
                ns = expr.object.name
                if expr.method in self.namespace_map[ns]:
                    mangled_fn = self.namespace_map[ns][expr.method]
                    args = [self.rewrite_expr(a) for a in expr.args]
                    return CallExpr(callee=mangled_fn, args=args)
            obj = self.rewrite_expr(expr.object)
            args = [self.rewrite_expr(a) for a in expr.args]
            return MethodCallExpr(object=obj, method=expr.method, args=args, is_indirect=expr.is_indirect)

        # 2. Scope access: math::add(10, 20) or math::PI
        elif isinstance(expr, ScopeAccessExpr):
            if expr.scope in self.namespace_map:
                ns = expr.scope
                if expr.member in self.namespace_map[ns]:
                    mangled = self.namespace_map[ns][expr.member]
                    return IdentifierExpr(name=mangled)
            return expr

        # 3. Direct function call or math_add
        elif isinstance(expr, CallExpr):
            callee = expr.callee
            args = [self.rewrite_expr(a) for a in expr.args]
            # Check if callee is a direct imported symbol
            if callee in self.direct_symbol_map:
                return CallExpr(callee=self.direct_symbol_map[callee], args=args)
            # Check if callee is written as math_add (from math::add)
            for ns, symbols in self.namespace_map.items():
                if callee.startswith(f"{ns}_"):
                    mem = callee[len(ns) + 1:]
                    if mem in symbols:
                        return CallExpr(callee=symbols[mem], args=args)
            return CallExpr(callee=callee, args=args)

        # 4. Member access: math.PI
        elif isinstance(expr, MemberAccessExpr):
            if isinstance(expr.object, IdentifierExpr) and expr.object.name in self.namespace_map:
                ns = expr.object.name
                if expr.member in self.namespace_map[ns]:
                    mangled = self.namespace_map[ns][expr.member]
                    return IdentifierExpr(name=mangled)
            return MemberAccessExpr(object=self.rewrite_expr(expr.object), member=expr.member)

        # 5. Identifier: direct imported constant or variable
        elif isinstance(expr, IdentifierExpr):
            if expr.name in self.direct_symbol_map:
                return IdentifierExpr(name=self.direct_symbol_map[expr.name])
            return expr

        # 6. Struct initialization: math.Vector { x: 1, y: 2 } or math::Vector { ... }
        elif isinstance(expr, StructInitExpr):
            s_name = expr.struct_name
            for ns, types in self.namespace_types.items():
                if s_name.startswith(f"{ns}.") or s_name.startswith(f"{ns}::"):
                    base = s_name[len(ns) + 1:].lstrip(":")
                    if base in types:
                        s_name = types[base]
                        break
            else:
                if s_name in self.direct_type_map:
                    s_name = self.direct_type_map[s_name]

            fields = [(f_name, self.rewrite_expr(f_val)) for f_name, f_val in expr.field_inits]
            return StructInitExpr(struct_name=s_name, field_inits=fields)

        elif isinstance(expr, IndirectMemberAccessExpr):
            return IndirectMemberAccessExpr(object=self.rewrite_expr(expr.object), member=expr.member)

        elif isinstance(expr, BinaryOp):
            return BinaryOp(left=self.rewrite_expr(expr.left), operator=expr.operator, right=self.rewrite_expr(expr.right))

        elif isinstance(expr, UnaryOp):
            return UnaryOp(operator=expr.operator, operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, AddressOfExpr):
            return AddressOfExpr(operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, DerefExpr):
            return DerefExpr(operand=self.rewrite_expr(expr.operand))

        elif isinstance(expr, IndexExpr):
            return IndexExpr(array=self.rewrite_expr(expr.array), index=self.rewrite_expr(expr.index))

        elif isinstance(expr, ArrayLiteralExpr):
            return ArrayLiteralExpr(elements=[self.rewrite_expr(e) for e in expr.elements])

        elif isinstance(expr, ArrayRepeatInitExpr):
            return ArrayRepeatInitExpr(value=self.rewrite_expr(expr.value), count=self.rewrite_expr(expr.count))

        elif isinstance(expr, CastExpr):
            t = self._map_type(expr.target_type)
            return CastExpr(expr=self.rewrite_expr(expr.expr), target_type=t)

        elif isinstance(expr, SizeofExpr):
            t = self._map_type(expr.target_type)
            return SizeofExpr(target_type=t)

        return expr
