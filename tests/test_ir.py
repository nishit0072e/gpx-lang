"""
Unit tests for the GPX Intermediate Representation (IR) and Virtual Machine (VM).
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine


class TestIRAndVM(unittest.TestCase):
    def run_gpx(self, src: str):
        tokens = Lexer(src).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_module = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir_module)
        return vm.run("main")

    def test_arithmetic_execution(self):
        src = """
        fn main() -> int {
            let a = 10;
            let b = 20;
            return a + b * 3;
        }
        """
        result = self.run_gpx(src)
        self.assertEqual(result, 70)

    def test_while_loop_execution(self):
        src = """
        fn main() -> int {
            let i = 0;
            let total = 0;
            while i <= 5 {
                total = total + i;
                i = i + 1;
            }
            return total;
        }
        """
        # 0 + 1 + 2 + 3 + 4 + 5 = 15
        result = self.run_gpx(src)
        self.assertEqual(result, 15)

    def test_recursive_fibonacci(self):
        src = """
        fn fib(n: int) -> int {
            if n <= 1 {
                return n;
            }
            return fib(n - 1) + fib(n - 2);
        }
        fn main() -> int {
            return fib(7);
        }
        """
        # fib(7) = 13
        result = self.run_gpx(src)
        self.assertEqual(result, 13)

    def test_nested_if_else(self):
        src = """
        fn classify(n: int) -> int {
            if n > 0 {
                return 1;
            } else {
                if n < 0 {
                    return -1;
                } else {
                    return 0;
                }
            }
        }
        fn main() -> int {
            return classify(-42);
        }
        """
        result = self.run_gpx(src)
        self.assertEqual(result, -1)


if __name__ == "__main__":
    unittest.main()
