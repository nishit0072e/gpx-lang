"""
Unit tests for the GPX Code Generation Backends (C & RISC-V).
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.backends.codegen_c import CCodeGen
from compiler.backends.codegen_riscv import RISCVCodeGen


class TestCodeGen(unittest.TestCase):
    def get_ir(self, src: str):
        tokens = Lexer(src).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        return IRGenerator().generate(ast)

    def test_c_code_generation(self):
        src = """
        fn add(a: int, b: int) -> int {
            return a + b;
        }
        fn main() -> int {
            return add(10, 20);
        }
        """
        ir_mod = self.get_ir(src)
        c_code = CCodeGen().generate(ir_mod)

        self.assertIn("#include <stdio.h>", c_code)
        self.assertTrue(
            "int32_t add(int32_t a, int32_t b);" in c_code or "int64_t add(int64_t a, int64_t b);" in c_code
        )
        self.assertIn("int main()", c_code)
        self.assertIn("add(", c_code)

    def test_riscv_code_generation(self):
        src = """
        fn square(x: int) -> int {
            return x * x;
        }
        fn main() -> int {
            return square(5);
        }
        """
        ir_mod = self.get_ir(src)
        s_code = RISCVCodeGen().generate(ir_mod)

        self.assertIn(".section .text", s_code)
        self.assertIn(".globl main", s_code)
        self.assertIn(".globl square", s_code)
        self.assertIn("mul", s_code)
        self.assertIn("ret", s_code)


if __name__ == "__main__":
    unittest.main()
