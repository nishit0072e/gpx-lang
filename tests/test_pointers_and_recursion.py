import unittest
import subprocess
import tempfile
import os
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestPointersAndRecursion(unittest.TestCase):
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

    def _compile_and_run_native_c(self, source_code: str) -> str:
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No native C compiler (gcc/clang/cc) found on host system")

        c_code = self._compile_c(source_code)
        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "prog.c"
            exe_file = Path(tmp_dir) / ("prog.exe" if os.name == "nt" else "prog")
            c_file.write_text(c_code, encoding="utf-8")

            compile_cmd = [cc, str(c_file), "-O2", "-o", str(exe_file)]
            comp_res = subprocess.run(compile_cmd, capture_output=True, text=True)
            self.assertEqual(comp_res.returncode, 0, f"C compilation failed: {comp_res.stderr}")

            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True, timeout=5)
            return run_res.stdout.strip()

    def test_basic_pointer_and_deref(self):
        source = """
        fn main(): int {
            let x: int = 42;
            let p: *int = &x;
            *p = 100;
            return x;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 100)

        c_code = self._compile_c(source)
        self.assertIn("int64_t* p = NULL;", c_code)
        self.assertIn("&x", c_code)
        self.assertIn("*p =", c_code)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "100")

    def test_double_pointer(self):
        source = """
        fn main(): int {
            let a: int = 5;
            let p: *int = &a;
            let pp: **int = &p;
            **pp = 99;
            return a;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 99)

        c_code = self._compile_c(source)
        self.assertIn("int64_t** pp = NULL;", c_code)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "99")

    def test_pass_by_pointer_swap(self):
        source = """
        fn swap(a: *int, b: *int) {
            let temp = *a;
            *a = *b;
            *b = temp;
        }

        fn main(): int {
            let x = 10;
            let y = 20;
            swap(&x, &y);
            return x * 100 + y;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 2010)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "2010")

    def test_direct_recursion_factorial(self):
        source = """
        fn factorial(n: int) -> int {
            if n <= 1 {
                return 1;
            }
            return n * factorial(n - 1);
        }

        fn main(): int {
            return factorial(5);
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 120)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "120")

    def test_direct_recursion_fibonacci(self):
        source = """
        fn fib(n: int) -> int {
            if n <= 0 {
                return 0;
            }
            if n == 1 {
                return 1;
            }
            return fib(n - 1) + fib(n - 2);
        }

        fn main(): int {
            return fib(10);
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 55)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "55")

    def test_mutual_recursion(self):
        source = """
        fn is_even(n: int) -> bool {
            if n == 0 {
                return true;
            }
            return is_odd(n - 1);
        }

        fn is_odd(n: int) -> bool {
            if n == 0 {
                return false;
            }
            return is_even(n - 1);
        }

        fn main(): int {
            if is_even(10) && is_odd(7) && !is_even(3) {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 1)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "1")

    def test_pointer_to_struct_and_arrow(self):
        source = """
        struct Point {
            x: int;
            y: int;
        }

        fn set_point(p: *Point, new_x: int, new_y: int) {
            p->x = new_x;
            p->y = new_y;
        }

        fn main(): int {
            let pt = Point { x: 5, y: 10 };
            set_point(&pt, 40, 60);
            let ptr: *Point = &pt;
            return ptr->x + ptr->y;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 100)

        c_code = self._compile_c(source)
        self.assertIn("Point* ptr = NULL;", c_code)
        self.assertIn("ptr->x", c_code)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "100")

    def test_null_pointer_literal(self):
        source = """
        fn main(): int {
            let p: *int = null;
            if p == null {
                let x = 123;
                p = &x;
                if p != null {
                    return *p;
                }
            }
            return 0;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 123)

        out = self._compile_and_run_native_c(source)
        self.assertEqual(out, "123")


if __name__ == "__main__":
    unittest.main()
