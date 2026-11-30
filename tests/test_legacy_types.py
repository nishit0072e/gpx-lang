"""
Tests for GPX Legacy Data Types:
bool, byte, short, int, long, char, float, double, string.
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.symbols import (
    BYTE_TYPE, SHORT_TYPE, INT_TYPE, LONG_TYPE, CHAR_TYPE,
    FLOAT_TYPE, DOUBLE_TYPE, BOOL_TYPE, STRING_TYPE
)


class TestLegacyDataTypes(unittest.TestCase):
    def analyze_source(self, source: str):
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        return ast, analyzer

    def run_source_in_vm(self, source: str):
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir_mod)
        return vm.run("main"), vm.output_log

    def test_declarations_all_legacy_types(self):
        src = """
        fn main() -> int {
            let b: byte = 100;
            let s: short = 30000;
            let i: int = 100000;
            let l: long = 9000000000;
            let c: char = 'Z';
            let f: float = 3.14;
            let d: double = 2.718281828;
            let flag: bool = true;
            let msg: string = "legacy types test";
            return 0;
        }
        """
        ast, analyzer = self.analyze_source(src)
        self.assertIsNotNone(ast)

    def test_byte_overflow_detected(self):
        src = """
        fn main() -> int {
            let b: byte = 200; // byte max is 127
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_source(src)
        self.assertIn("Type mismatch", str(ctx.exception))

    def test_short_overflow_detected(self):
        src = """
        fn main() -> int {
            let s: short = 70000; // short max is 32767
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_source(src)
        self.assertIn("Type mismatch", str(ctx.exception))

    def test_widening_assignment(self):
        src = """
        fn main() -> int {
            let b: byte = 42;
            let s: short = b;
            let i: int = s;
            let l: long = i;
            let d: double = l;
            return 0;
        }
        """
        ast, analyzer = self.analyze_source(src)
        self.assertIsNotNone(ast)

    def test_narrowing_assignment_rejected(self):
        src = """
        fn main() -> int {
            let i: int = 42;
            let b: byte = i; // Narrowing without explicit cast is disallowed
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_source(src)
        self.assertIn("Type mismatch", str(ctx.exception))

    def test_float_arithmetic_in_vm(self):
        src = """
        fn main() -> double {
            let a: double = 10.5;
            let b: double = 2.5;
            let sum: double = a + b;
            let diff: double = a - b;
            let prod: double = a * b;
            let quot: double = a / b;
            print(sum);
            print(diff);
            print(prod);
            print(quot);
            return quot;
        }
        """
        ret, log = self.run_source_in_vm(src)
        self.assertEqual(ret, 4.2)
        self.assertEqual(log, ["13.0", "8.0", "26.25", "4.2"])

    def test_char_literal_in_vm(self):
        src = """
        fn main() -> int {
            let ch: char = 'A';
            let newline: char = '\\n';
            print(ch);
            return 0;
        }
        """
        ret, log = self.run_source_in_vm(src)
        self.assertEqual(ret, 0)
        self.assertEqual(log, ["A"])

    def test_mixed_numeric_operations(self):
        src = """
        fn main() -> double {
            let i: int = 5;
            let d: double = 2.5;
            let result: double = i * d;
            return result;
        }
        """
        ret, log = self.run_source_in_vm(src)
        self.assertEqual(ret, 12.5)

    def test_modulo_on_float_rejected(self):
        src = """
        fn main() -> int {
            let f: float = 3.14;
            let res = f % 2.0;
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_source(src)
        self.assertIn("Modulo operator '%' is not supported for floating-point", str(ctx.exception))

    def test_c_codegen_with_legacy_types(self):
        from compiler.backends.codegen_c import CCodeGen
        src = """
        fn main() -> double {
            let b: byte = 10;
            let s: short = 20;
            let i: int = 30;
            let l: long = 40;
            let c: char = 'A';
            let f: float = 1.5;
            let d: double = 2.5;
            print(b);
            print(c);
            print(d);
            return d;
        }
        """
        ast, analyzer = self.analyze_source(src)
        ir_mod = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir_mod)
        self.assertIn("double d", c_code)
        self.assertIn("int64_t b", c_code)
        self.assertIn("gpx_print_double", c_code)
        self.assertIn("gpx_print_int", c_code)


if __name__ == "__main__":
    unittest.main()
