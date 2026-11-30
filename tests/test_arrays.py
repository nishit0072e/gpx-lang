import unittest
import subprocess
import tempfile
import os
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine, VMError
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestFixedSizeArrays(unittest.TestCase):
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

    def test_array_literal_and_indexing(self):
        source = """
        fn main(): int {
            let nums: [int; 5] = [10, 20, 30, 40, 50];
            return nums[0] + nums[2] + nums[4];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 90)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "90")

    def test_array_mutation(self):
        source = """
        fn main(): int {
            let nums: [int; 3] = [1, 2, 3];
            nums[1] = 99;
            return nums[1];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 99)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "99")

    def test_array_repeat_initialization(self):
        source = """
        fn main(): int {
            let zeros: [int; 6] = [0; 6];
            zeros[3] = 42;
            return zeros[0] + zeros[3];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 42)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "42")

    def test_array_uninitialized_default_zero(self):
        source = """
        fn main(): int {
            let arr: [int; 4];
            arr[0] = 5;
            arr[2] = 15;
            return arr[0] + arr[1] + arr[2] + arr[3];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 20)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "20")

    def test_array_in_loop(self):
        source = """
        fn main(): int {
            let arr: [int; 5] = [0; 5];
            for (let i: int = 0; i < 5; i = i + 1) {
                arr[i] = (i + 1) * 10;
            }
            let sum: int = 0;
            for (let j: int = 0; j < 5; j = j + 1) {
                sum = sum + arr[j];
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 150)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "150")

    def test_array_element_pointer(self):
        source = """
        fn main(): int {
            let arr: [int; 4] = [10, 20, 30, 40];
            let p: *int = &arr[2];
            *p = 777;
            return arr[2];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertEqual(ret, 777)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, "777")

    def test_array_of_doubles(self):
        source = """
        fn main(): double {
            let vals: [double; 3] = [1.5, 2.5, 3.5];
            vals[1] = 10.0;
            return vals[0] + vals[1] + vals[2];
        }
        """
        ret, _ = self._run_vm(source)
        self.assertAlmostEqual(ret, 15.0)
        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(float(c_out), 15.0)

    def test_array_with_printf(self):
        source = """
        fn main(): int {
            let primes: [int; 4] = [2, 3, 5, 7];
            for (let i: int = 0; i < 4; i = i + 1) {
                printf("%d ", primes[i]);
            }
            return 0;
        }
        """
        _, log = self._run_vm(source)
        self.assertEqual("".join(log).strip(), "2 3 5 7")
        c_out = self._compile_and_run_native_c(source)
        self.assertIn("2 3 5 7", c_out)

    def test_compile_time_bounds_check(self):
        source = """
        fn main(): int {
            let arr: [int; 3] = [1, 2, 3];
            return arr[5];
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().visit(ast)
        self.assertIn("out of bounds", str(ctx.exception).lower())

    def test_type_mismatch_element_assign(self):
        source = """
        fn main(): int {
            let arr: [int; 3] = [1, 2, 3];
            arr[0] = "hello";
            return 0;
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().visit(ast)

    def test_runtime_vm_bounds_check(self):
        source = """
        fn main(): int {
            let arr: [int; 3] = [1, 2, 3];
            let idx: int = 10;
            return arr[idx];
        }
        """
        with self.assertRaises(VMError) as ctx:
            self._run_vm(source)
        self.assertIn("out of bounds", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
