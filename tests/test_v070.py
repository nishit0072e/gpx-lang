import unittest
import subprocess
import tempfile
import os
from pathlib import Path

from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestV070Features(unittest.TestCase):
    def _run_vm(self, source_code: str):
        processed = Preprocessor().process(source_code)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        vm = IRVirtualMachine(opt_module)
        ret = vm.run()
        return ret, vm.output_log

    def _compile_c(self, source_code: str) -> str:
        processed = Preprocessor().process(source_code)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        c_code = CCodeGen().generate(opt_module)
        return c_code

    def _compile_and_run_native_c(self, source_code: str) -> list[str]:
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No native C compiler found on host system")

        c_code = self._compile_c(source_code)
        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "prog.c"
            exe_file = Path(tmp_dir) / ("prog.exe" if os.name == "nt" else "prog")
            c_file.write_text(c_code, encoding="utf-8")

            compile_cmd = [cc, str(c_file), "-O2", "-o", str(exe_file)]
            comp_res = subprocess.run(compile_cmd, capture_output=True, text=True)
            self.assertEqual(comp_res.returncode, 0, f"C compilation failed: {comp_res.stderr}\nCode:\n{c_code}")

            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True, timeout=5)
            return run_res.stdout.splitlines()

    # =========================================================================
    # 1. Loop Control Flow: break & continue
    # =========================================================================

    def test_while_break(self):
        code = """
        fn main(): int {
            let i: int = 0;
            let sum: int = 0;
            while (i < 10) {
                if (i == 5) {
                    break;
                }
                sum = sum + i;
                i = i + 1;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 0 + 1 + 2 + 3 + 4)  # 10

    def test_while_continue(self):
        code = """
        fn main(): int {
            let i: int = 0;
            let count: int = 0;
            while (i < 10) {
                i = i + 1;
                if (i % 2 == 0) {
                    continue;
                }
                count = count + 1;
            }
            return count;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 5)  # 1, 3, 5, 7, 9

    def test_for_break(self):
        code = """
        fn main(): int {
            let sum: int = 0;
            for (let i: int = 0; i < 20; i = i + 1) {
                if (i >= 5) {
                    break;
                }
                sum = sum + i;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 10)

    def test_for_continue(self):
        code = """
        fn main(): int {
            let sum: int = 0;
            for (let i: int = 0; i < 6; i = i + 1) {
                if (i == 3) {
                    continue;
                }
                sum = sum + i;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 0 + 1 + 2 + 4 + 5)  # 12

    def test_dowhile_break_continue(self):
        code = """
        fn main(): int {
            let i: int = 0;
            let sum: int = 0;
            do {
                i = i + 1;
                if (i == 2) {
                    continue;
                }
                if (i == 5) {
                    break;
                }
                sum = sum + i;
            } while (i < 10);
            return sum;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 1 + 3 + 4)  # 8

    def test_foreach_break_continue(self):
        code = """
        fn main(): int {
            let sum: int = 0;
            for x in 0..10 {
                if (x == 2) {
                    continue;
                }
                if (x == 5) {
                    break;
                }
                sum = sum + x;
            }
            return sum;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 0 + 1 + 3 + 4)  # 8

    def test_nested_loops_break(self):
        code = """
        fn main(): int {
            let hits: int = 0;
            for (let i: int = 0; i < 4; i = i + 1) {
                for (let j: int = 0; j < 4; j = j + 1) {
                    if (j == 2) {
                        break;
                    }
                    hits = hits + 1;
                }
            }
            return hits;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 4 * 2)  # 8

    def test_break_outside_loop_rejected(self):
        code = """
        fn main(): int {
            break;
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            tokens = Lexer(code).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().visit(ast)
        self.assertIn("'break' statement cannot be used outside of a loop", str(ctx.exception))

    def test_continue_outside_loop_rejected(self):
        code = """
        fn main(): int {
            continue;
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            tokens = Lexer(code).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().visit(ast)
        self.assertIn("'continue' statement cannot be used outside of a loop", str(ctx.exception))

    # =========================================================================
    # 2. Type Casting Operator: expr as Type
    # =========================================================================

    def test_numeric_casts(self):
        code = """
        fn main(): int {
            let d: double = 42.85;
            let i: int = d as int;
            let d2: double = i as double;
            let c: char = 65 as char;
            let code_val: int = c as int;
            let b: bool = 1 as bool;
            let b_int: int = b as int;

            print(i);
            print(code_val);
            print(b_int);
            return i;
        }
        """
        ret, logs = self._run_vm(code)
        self.assertEqual(ret, 42)
        self.assertEqual(logs[0], "42")
        self.assertEqual(logs[1], "65")
        self.assertEqual(logs[2], "1")

    def test_cast_precedence(self):
        code = """
        fn main(): int {
            // 'as' binds tighter than addition: 10 + 2.7 as int == 10 + 2 == 12
            let r1: int = 10 + 2.7 as int;
            // Parenthesized cast: (10 + 2.7) as int == 12.7 as int == 12
            let r2: int = (10 + 2.7) as int;
            return r1 + r2;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 24)

    def test_pointer_casts(self):
        code = """
        #include <memory.gpx>
        fn main(): int {
            let raw: *void = malloc(8);
            let int_ptr: *int = raw as *int;
            *int_ptr = 999;
            let back_to_void: *void = int_ptr as *void;
            let final_ptr: *int = back_to_void as *int;
            let val: int = *final_ptr;
            free(raw);
            return val;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 999)

    def test_null_cast(self):
        code = """
        fn main(): int {
            let p: *int = null as *int;
            if (p == null) {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self._run_vm(code)
        self.assertEqual(ret, 1)

    # =========================================================================
    # 3. Standard Library <io.gpx>: File I/O Operations
    # =========================================================================

    def test_file_io_without_include_rejected(self):
        code = """
        fn main(): int {
            let f: *void = fopen("test.txt", "w");
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            tokens = Lexer(code).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().visit(ast)
        self.assertIn("Standard I/O operations require '#include <io.gpx>'", str(ctx.exception))

    def test_high_level_file_io(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_file = Path(tmp_dir) / "greeting.txt"
            escaped_path = str(test_file).replace("\\", "\\\\")
            code = f"""
            #include <io.gpx>
            fn main(): int {{
                let path: string = "{escaped_path}";
                let ok_w: int = write_file(path, "Hello from GPX v0.7.0!");
                let exists: int = file_exists(path);
                let content: string = read_file(path);
                let ok_a: int = append_file(path, " Appended line.");
                let full_content: string = read_file(path);

                print(exists);
                print(content);
                print(full_content);
                return exists;
            }}
            """
            ret, logs = self._run_vm(code)
            self.assertEqual(ret, 1)
            self.assertEqual(logs[0], "1")
            self.assertEqual(logs[1], "Hello from GPX v0.7.0!")
            self.assertEqual(logs[2], "Hello from GPX v0.7.0! Appended line.")

    def test_stream_file_io(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_file = Path(tmp_dir) / "stream.txt"
            escaped_path = str(test_file).replace("\\", "\\\\")
            code = f"""
            #include <io.gpx>
            fn main(): int {{
                let path: string = "{escaped_path}";
                let fp: *void = fopen(path, "w");
                if (fp == null) {{
                    return 0;
                }}
                let msg: string = "StreamData";
                let written: int = fwrite(msg as *void, 1, 10, fp);
                let pos: int = ftell(fp);
                fflush(fp);
                fclose(fp);

                let exists: int = file_exists(path);
                return pos;
            }}
            """
            ret, _ = self._run_vm(code)
            self.assertEqual(ret, 10)

    # =========================================================================
    # 4. Native C Compilation & Execution Verification
    # =========================================================================

    def test_native_c_loop_controls_and_casts(self):
        code = """
        fn main(): int {
            let sum: int = 0;
            for (let i: int = 0; i < 10; i = i + 1) {
                if (i % 2 == 1) {
                    continue;
                }
                if (i >= 8) {
                    break;
                }
                let d: double = i as double;
                sum = sum + (d as int);
            }
            print(sum);
            return sum;
        }
        """
        output = self._compile_and_run_native_c(code)
        # 0 + 2 + 4 + 6 = 12
        self.assertIn("12", output)

    def test_native_c_file_io(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_file = Path(tmp_dir) / "native_test.txt"
            escaped_path = str(test_file).replace("\\", "\\\\")
            code = f"""
            #include <io.gpx>
            fn main(): int {{
                let path: string = "{escaped_path}";
                write_file(path, "Native GPX File I/O Success");
                let text: string = read_file(path);
                print(text);
                return 0;
            }}
            """
            output = self._compile_and_run_native_c(code)
            self.assertIn("Native GPX File I/O Success", output)


if __name__ == "__main__":
    unittest.main()
