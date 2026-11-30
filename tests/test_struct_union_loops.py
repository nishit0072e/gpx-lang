import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestStructUnionLoops(unittest.TestCase):
    def _run_vm(self, source_code: str):
        tokens = Lexer(source_code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        vm = IRVirtualMachine(opt_module)
        ret = vm.run()
        return ret, vm.output_log

    def _compile_c(self, source_code: str) -> str:
        tokens = Lexer(source_code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        c_code = CCodeGen().generate(opt_module)
        return c_code

    def test_struct_declaration_and_access(self):
        source = """
        struct Point {
            x: int;
            y: int;
        }

        fn main(): int {
            let p = Point { x: 15, y: 25 };
            return p.x + p.y;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 40)

        c_code = self._compile_c(source)
        self.assertIn("typedef struct Point", c_code)
        self.assertTrue("int32_t x;" in c_code or "int64_t x;" in c_code)
        self.assertTrue("int32_t y;" in c_code or "int64_t y;" in c_code)

    def test_struct_member_assignment(self):
        source = """
        struct Vector {
            x: int;
            y: int;
        }

        fn main(): int {
            let v = Vector { x: 1, y: 2 };
            v.x = 100;
            v.y = 200;
            return v.x + v.y;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 300)

    def test_union_declaration_and_access(self):
        source = """
        union Data {
            i: int;
            f: float;
        }

        fn main(): int {
            let d: Data;
            d.i = 42;
            return d.i;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 42)

        c_code = self._compile_c(source)
        self.assertIn("typedef union Data", c_code)
        self.assertTrue("int32_t i;" in c_code or "int64_t i;" in c_code)
        self.assertIn("double f;", c_code)

    def test_for_loop(self):
        source = """
        fn main(): int {
            let sum = 0;
            for (let i = 0; i <= 5; i = i + 1) {
                sum = sum + i;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(source)
        # 0 + 1 + 2 + 3 + 4 + 5 = 15
        self.assertEqual(ret, 15)

    def test_foreach_loop(self):
        source = """
        fn main(): int {
            let sum = 0;
            for x in 1..6 {
                sum = sum + x;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(source)
        # 1 + 2 + 3 + 4 + 5 = 15
        self.assertEqual(ret, 15)

    def test_do_while_loop(self):
        source = """
        fn main(): int {
            let count = 0;
            do {
                count = count + 2;
            } while (count < 10);
            return count;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 10)

    def test_do_while_executes_at_least_once(self):
        source = """
        fn main(): int {
            let executed = 0;
            do {
                executed = executed + 1;
            } while (executed < 0);
            return executed;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 1)

    def test_while_loop(self):
        source = """
        fn main(): int {
            let n = 5;
            let fact = 1;
            while (n > 1) {
                fact = fact * n;
                n = n - 1;
            }
            return fact;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 120)

    def test_nested_loops_and_struct(self):
        source = """
        struct Accumulator {
            total: int;
        }

        fn main(): int {
            let acc = Accumulator { total: 0 };
            for i in 0..3 {
                for (let j = 0; j < 3; j = j + 1) {
                    acc.total = acc.total + 1;
                }
            }
            return acc.total;
        }
        """
        ret, _ = self._run_vm(source)
        # 3 * 3 = 9
        self.assertEqual(ret, 9)


if __name__ == "__main__":
    unittest.main()
