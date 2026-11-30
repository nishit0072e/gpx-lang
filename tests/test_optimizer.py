"""
Unit tests for the GPX Intermediate Representation (IR) Optimizer.
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator, LoadConst
from compiler.optimizer import IROptimizer


class TestOptimizer(unittest.TestCase):
    def optimize_src(self, src: str):
        tokens = Lexer(src).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_module = IRGenerator().generate(ast)
        return IROptimizer().optimize(ir_module)

    def test_constant_folding(self):
        src = """
        fn main() -> int {
            let x = 10 + 20 * 2;
            return x;
        }
        """
        opt_mod = self.optimize_src(src)
        main_fn = opt_mod.functions[0]
        # x should be assigned 50 directly
        has_50 = any(isinstance(i, LoadConst) and i.value == 50 for i in main_fn.instructions)
        self.assertTrue(has_50, "Expected constant 50 to be folded at compile time")

    def test_algebraic_simplifications(self):
        src = """
        fn test(n: int) -> int {
            let a = n + 0;
            let b = a * 1;
            let c = b * 0;
            return c;
        }
        """
        opt_mod = self.optimize_src(src)
        fn = opt_mod.functions[0]
        # c should be folded to 0
        has_0 = any(isinstance(i, LoadConst) and i.value == 0 for i in fn.instructions)
        self.assertTrue(has_0)

    def test_unreachable_code_removal(self):
        src = """
        fn test() -> int {
            return 42;
            let dead = 999;
        }
        """
        opt_mod = self.optimize_src(src)
        fn = opt_mod.functions[0]
        # Instructions after return should be pruned
        has_999 = any(isinstance(i, LoadConst) and i.value == 999 for i in fn.instructions)
        self.assertFalse(has_999, "Dead code after return should be pruned")


if __name__ == "__main__":
    unittest.main()
