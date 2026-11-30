import unittest
import subprocess
import tempfile
import os
from pathlib import Path

from compiler.preprocessor import Preprocessor, PreprocessorError
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestStrings(unittest.TestCase):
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

    def _compile_and_run_native_c(self, source_code: str) -> str:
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
            self.assertEqual(comp_res.returncode, 0, f"C compilation failed: {comp_res.stderr}")

            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True, timeout=5)
            return run_res.stdout.splitlines()

    def test_unimported_string_operations_rejected(self):
        source = """
        fn main(): int {
            let s: string = "hello";
            let n: int = strlen(s);
            return n;
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().visit(ast)
        self.assertIn("String library operations require '#include <string.gpx>'", str(ctx.exception))

    def test_string_concatenation_operator(self):
        source = """
        #include <string.gpx>
        fn main(): int {
            let part1: string = "Hello";
            let part2: string = ", ";
            let part3: string = "GPX";
            let part4: string = "!";
            let full: string = part1 + part2 + part3 + part4;
            print(full);
            return strlen(full);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 11)
        self.assertEqual(logs, ["Hello, GPX!"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["Hello, GPX!", "11"])

    def test_string_indexing_char_read(self):
        source = """
        fn main(): void {
            let msg: string = "Antigravity";
            let first: char = msg[0];
            let fourth: char = msg[4];
            print(first);
            print(fourth);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["A", "g"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["A", "g"])

    def test_string_immutability_rejection(self):
        source = """
        fn main(): void {
            let msg: string = "Immutable";
            msg[0] = 'X';
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().visit(ast)
        self.assertIn("Cannot mutate characters in immutable string", str(ctx.exception))

    def test_string_comparisons(self):
        source = """
        fn main(): void {
            let a: string = "apple";
            let b: string = "banana";
            let a2: string = "apple";

            if (a == a2) {
                print("eq: pass");
            }
            if (a != b) {
                print("neq: pass");
            }
            if (a < b) {
                print("lt: pass");
            }
            if (b > a) {
                print("gt: pass");
            }
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["eq: pass", "neq: pass", "lt: pass", "gt: pass"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["eq: pass", "neq: pass", "lt: pass", "gt: pass"])

    def test_builtin_string_transforms(self):
        source = """
        #include <string.gpx>
        fn main(): void {
            let orig: string = "  Hello World  ";
            let trimmed: string = str_trim(orig);
            let upper: string = str_to_upper(trimmed);
            let lower: string = str_to_lower(upper);

            print(trimmed);
            print(upper);
            print(lower);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["Hello World", "HELLO WORLD", "hello world"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["Hello World", "HELLO WORLD", "hello world"])

    def test_builtin_substring_and_search(self):
        source = """
        #include <string.gpx>
        fn main(): void {
            let text: string = "Antigravity Coding Assistant";
            let sub: string = substr(text, 12, 6); // "Coding"
            let has_assist: bool = str_contains(text, "Assistant");
            let starts_anti: bool = str_starts_with(text, "Anti");
            let ends_ant: bool = str_ends_with(text, "ant");
            let idx: int = str_index_of(text, "Coding");

            print(sub);
            print(has_assist);
            print(starts_anti);
            print(ends_ant);
            print(idx);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["Coding", "true", "true", "true", "12"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["Coding", "true", "true", "true", "12"])

    def test_builtin_numeric_conversion_and_repeat_replace(self):
        source = """
        #include <string.gpx>
        fn main(): void {
            let num: int = 2026;
            let str_num: string = int_to_str(num);
            let parsed_back: int = str_to_int(str_num);

            let dots: string = str_repeat(".", 4);
            let replaced: string = str_replace("cat, cat, bat", "cat", "dog");

            print(str_num);
            print(parsed_back);
            print(dots);
            print(replaced);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["2026", "2026", "....", "dog, dog, bat"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["2026", "2026", "....", "dog, dog, bat"])

    def test_null_string_handling(self):
        source = """
        #include <string.gpx>
        fn main(): void {
            let s: string = null;
            let len: int = strlen(s);
            let concat: string = "prefix: " + s;
            print(len);
            print(concat);
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["0", "prefix: "])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["0", "prefix: "])

    def test_string_header_variations_and_utilities(self):
        # Test #include <string>, #include "string.gpx", and str_is_empty
        source = """
        #include <string>
        #include "string.gpx"
        fn main(): void {
            let empty: string = "";
            let filled: string = "GPX";
            print(str_is_empty(empty));
            print(str_is_empty(filled));
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(logs, ["true", "false"])

        c_out = self._compile_and_run_native_c(source)
        self.assertEqual(c_out, ["true", "false"])

    def test_type_error_string_concat_mismatch(self):
        source = """
        fn main(): void {
            let s: string = "val: " + 42;
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError):
            SemanticAnalyzer().visit(ast)


if __name__ == "__main__":
    unittest.main()
