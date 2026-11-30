"""
Unit tests for the GPX Parser.
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.ast_nodes import (
    VarDecl, FunctionDecl, IfStmt, WhileStmt, BinaryOp, CallExpr, IntegerLiteral
)


class TestParser(unittest.TestCase):
    def parse_source(self, src: str):
        tokens = Lexer(src).tokenize()
        return Parser(tokens).parse()

    def test_var_decl(self):
        ast = self.parse_source("let x: int = 42;")
        self.assertEqual(len(ast.declarations), 1)
        decl = ast.declarations[0]
        self.assertIsInstance(decl, VarDecl)
        self.assertEqual(decl.name, "x")
        self.assertEqual(decl.type_annotation, "int")
        self.assertIsInstance(decl.initializer, IntegerLiteral)
        self.assertEqual(decl.initializer.value, 42)

    def test_operator_precedence(self):
        # 2 + 3 * 4 should parse as 2 + (3 * 4)
        ast = self.parse_source("let res = 2 + 3 * 4;")
        decl = ast.declarations[0]
        expr = decl.initializer
        self.assertIsInstance(expr, BinaryOp)
        self.assertEqual(expr.operator, "+")
        self.assertIsInstance(expr.right, BinaryOp)
        self.assertEqual(expr.right.operator, "*")

    def test_grouping_precedence(self):
        # (2 + 3) * 4 should parse as ((2 + 3) * 4)
        ast = self.parse_source("let res = (2 + 3) * 4;")
        decl = ast.declarations[0]
        expr = decl.initializer
        self.assertIsInstance(expr, BinaryOp)
        self.assertEqual(expr.operator, "*")
        self.assertIsInstance(expr.left, BinaryOp)
        self.assertEqual(expr.left.operator, "+")

    def test_function_decl(self):
        src = """
        fn add(a: int, b: int) -> int {
            return a + b;
        }
        """
        ast = self.parse_source(src)
        self.assertEqual(len(ast.declarations), 1)
        fn_decl = ast.declarations[0]
        self.assertIsInstance(fn_decl, FunctionDecl)
        self.assertEqual(fn_decl.name, "add")
        self.assertEqual(len(fn_decl.params), 2)
        self.assertEqual(fn_decl.return_type, "int")

    def test_control_flow(self):
        src = """
        fn check(x: int) {
            if x > 0 {
                return;
            } else {
                while x < 0 {
                    x = x + 1;
                }
            }
        }
        """
        ast = self.parse_source(src)
        fn_decl = ast.declarations[0]
        if_stmt = fn_decl.body.statements[0]
        self.assertIsInstance(if_stmt, IfStmt)
        self.assertIsNotNone(if_stmt.else_branch)


if __name__ == "__main__":
    unittest.main()
