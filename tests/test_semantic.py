"""
Unit tests for GPX Semantic Analysis & Type Checking.
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError


class TestSemanticAnalyzer(unittest.TestCase):
    def check_source(self, src: str):
        tokens = Lexer(src).tokenize()
        ast = Parser(tokens).parse()
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        return analyzer

    def test_valid_program(self):
        src = """
        let x: int = 10;
        let y: int = x + 5;
        fn double(val: int) -> int {
            return val * 2;
        }
        let z: int = double(y);
        """
        # Should not raise any exceptions
        self.check_source(src)

    def test_undeclared_variable(self):
        src = "let a = b + 10;"
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("Undefined identifier 'b'", str(ctx.exception))

    def test_duplicate_variable_in_same_scope(self):
        src = """
        let x: int = 1;
        let x: int = 2;
        """
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("already declared", str(ctx.exception))

    def test_variable_shadowing_allowed_in_inner_block(self):
        src = """
        let x: int = 10;
        if x > 5 {
            let x: int = 20; // Shadowing allowed in child block
        }
        """
        # Should pass without error
        self.check_source(src)

    def test_type_mismatch_assignment(self):
        src = 'let x: int = "hello";'
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("Type mismatch", str(ctx.exception))

    def test_invalid_binary_operator_types(self):
        src = 'let x = 10 + "hello";'
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("only operates on numeric operands", str(ctx.exception))

    def test_non_boolean_if_condition(self):
        src = """
        if 42 {
            let a = 1;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("must evaluate to 'bool'", str(ctx.exception))

    def test_function_arg_count_mismatch(self):
        src = """
        fn add(a: int, b: int) -> int {
            return a + b;
        }
        let res = add(10);
        """
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("expects 2 arguments, got 1", str(ctx.exception))

    def test_function_return_type_mismatch(self):
        src = """
        fn get_number() -> int {
            return "not a number";
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.check_source(src)
        self.assertIn("expected return type 'int', got 'string'", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
