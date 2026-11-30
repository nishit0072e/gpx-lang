"""
GPX Linter & Static Diagnostic Tool (compiler/lint.py)
Analyzes GPX source AST and tokens to report style, dead code, unused symbols, and anti-patterns.
"""

from __future__ import annotations
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.ast_nodes import (
    Program, FunctionDecl, StructDecl, InterfaceDecl, EnumDecl,
    VarDecl, Block, ReturnStmt, BreakStmt, ContinueStmt, IfStmt,
    WhileStmt, ForStmt, IdentifierExpr, CallExpr
)


class Diagnostic:
    def __init__(self, code: str, message: str, line: int = 1, col: int = 1, severity: str = "WARNING"):
        self.code = code
        self.message = message
        self.line = line
        self.col = col
        self.severity = severity

    def __str__(self) -> str:
        return f"[{self.severity}] {self.code} (line {self.line}, col {self.col}): {self.message}"


class GPXLinter:
    """Static analysis linter for GPX source code."""

    def __init__(self):
        self.diagnostics: List[Diagnostic] = []

    def lint_source(self, source: str, filename: str = "<source>") -> List[Diagnostic]:
        self.diagnostics.clear()
        try:
            tokens = Lexer(source).tokenize()
            ast = Parser(tokens).parse()
        except Exception as e:
            self.diagnostics.append(Diagnostic("GPX-E001", f"Syntax error during linting: {e}", 1, 1, "ERROR"))
            return list(self.diagnostics)

        self._check_top_level(ast)
        return list(self.diagnostics)

    def _check_top_level(self, program: Program) -> None:
        for decl in program.declarations:
            if isinstance(decl, FunctionDecl):
                self._check_function_decl(decl)
            elif isinstance(decl, StructDecl):
                self._check_struct_decl(decl)
            elif isinstance(decl, InterfaceDecl):
                self._check_interface_decl(decl)
            elif isinstance(decl, EnumDecl):
                self._check_enum_decl(decl)

    def _check_function_decl(self, fn: FunctionDecl) -> None:
        # 1. Naming convention
        clean_name = fn.name.split("_", 1)[-1] if "_" in fn.name else fn.name
        if not fn.is_operator and clean_name != "main" and not clean_name.startswith("operator"):
            if not self._is_snake_case(clean_name) and not self._is_camel_case(clean_name):
                self.diagnostics.append(
                    Diagnostic("GPX-W101", f"Function '{fn.name}' should use snake_case naming convention", 1, 1, "STYLE")
                )

        # 2. Empty function body check
        if isinstance(fn.body, Block):
            if not fn.body.statements:
                self.diagnostics.append(
                    Diagnostic("GPX-W102", f"Function '{fn.name}' has an empty body", 1, 1, "WARNING")
                )
            else:
                self._check_block_statements(fn.body, fn.name)

    def _check_struct_decl(self, st: StructDecl) -> None:
        if not self._is_pascal_case(st.name):
            self.diagnostics.append(
                Diagnostic("GPX-W103", f"Struct '{st.name}' should use PascalCase naming convention", 1, 1, "STYLE")
            )

    def _check_interface_decl(self, iface: InterfaceDecl) -> None:
        if not self._is_pascal_case(iface.name):
            self.diagnostics.append(
                Diagnostic("GPX-W104", f"Interface '{iface.name}' should use PascalCase naming convention", 1, 1, "STYLE")
            )

    def _check_enum_decl(self, en: EnumDecl) -> None:
        if not self._is_pascal_case(en.name):
            self.diagnostics.append(
                Diagnostic("GPX-W105", f"Enum '{en.name}' should use PascalCase naming convention", 1, 1, "STYLE")
            )

    def _check_block_statements(self, block: Block, func_name: str) -> None:
        # Detect unreachable statements following Return, Break, or Continue
        has_returned = False
        declared_vars: Dict[str, VarDecl] = {}
        used_vars: set = set()

        for stmt in block.statements:
            if has_returned:
                self.diagnostics.append(
                    Diagnostic("GPX-W201", f"Unreachable statement in function '{func_name}' after return/break", 1, 1, "WARNING")
                )
                break

            if isinstance(stmt, (ReturnStmt, BreakStmt, ContinueStmt)):
                has_returned = True

            if isinstance(stmt, VarDecl):
                declared_vars[stmt.name] = stmt

            self._collect_used_identifiers(stmt, used_vars)

        # Detect unused local variables
        for var_name, var_decl in declared_vars.items():
            # Exclude variables starting with underscore
            if not var_name.startswith("_") and var_name not in used_vars:
                self.diagnostics.append(
                    Diagnostic("GPX-W301", f"Unused variable '{var_name}' in function '{func_name}' (prefix with '_' to silence)", 1, 1, "INFO")
                )

    def _collect_used_identifiers(self, node: Any, used_set: set) -> None:
        if isinstance(node, IdentifierExpr):
            used_set.add(node.name)
        elif hasattr(node, "__dict__"):
            for k, v in node.__dict__.items():
                if k == "name" and isinstance(node, VarDecl):
                    continue
                if isinstance(v, list):
                    for item in v:
                        self._collect_used_identifiers(item, used_set)
                elif v and hasattr(v, "__dict__"):
                    self._collect_used_identifiers(v, used_set)

    @staticmethod
    def _is_snake_case(s: str) -> bool:
        return bool(re.match(r'^[a-z0-9_]+$', s))

    @staticmethod
    def _is_camel_case(s: str) -> bool:
        return bool(re.match(r'^[a-z][a-zA-Z0-9]*$', s))

    @staticmethod
    def _is_pascal_case(s: str) -> bool:
        return bool(re.match(r'^[A-Z][a-zA-Z0-9]*$', s))

    @classmethod
    def lint_file(cls, path: Path) -> List[Diagnostic]:
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        linter = cls()
        content = path.read_text(encoding="utf-8")
        diagnostics = linter.lint_source(content, filename=path.name)
        return diagnostics

