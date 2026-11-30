"""
Unit and Integration Tests for GPX Floating Point, Escape Sequences, and Format Specifiers.
"""

import unittest
import tempfile
from pathlib import Path
import subprocess
import shutil

from compiler.lexer import Lexer, TokenType
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen


class TestFloatingAndFormats(unittest.TestCase):
    def test_float_literals_lexer(self):
        code = "1.5 2.5f 3.5d .75 1.2e-3 4E+2 5f"
        lexer = Lexer(code)
        tokens = lexer.tokenize()

        self.assertEqual(tokens[0].type, TokenType.FLOAT)
        self.assertEqual(tokens[0].value, 1.5)
        self.assertTrue(tokens[0].is_double)

        self.assertEqual(tokens[1].type, TokenType.FLOAT)
        self.assertEqual(tokens[1].value, 2.5)
        self.assertFalse(tokens[1].is_double)

        self.assertEqual(tokens[2].type, TokenType.FLOAT)
        self.assertEqual(tokens[2].value, 3.5)
        self.assertTrue(tokens[2].is_double)

        self.assertEqual(tokens[3].type, TokenType.FLOAT)
        self.assertEqual(tokens[3].value, 0.75)

        self.assertEqual(tokens[4].type, TokenType.FLOAT)
        self.assertAlmostEqual(tokens[4].value, 0.0012)

        self.assertEqual(tokens[5].type, TokenType.FLOAT)
        self.assertEqual(tokens[5].value, 400.0)

        self.assertEqual(tokens[6].type, TokenType.FLOAT)
        self.assertEqual(tokens[6].value, 5.0)
        self.assertFalse(tokens[6].is_double)

    def test_escape_sequences_lexer(self):
        code = r'''
        let s = "Hello\tWorld!\nBell:\a Backspace:\b FormFeed:\f CR:\r VT:\v Quote:\" Slash:\\ Zero:\0 Hex:\x41 Oct:\102";
        let c1 = '\n';
        let c2 = '\x43';
        '''
        lexer = Lexer(code)
        tokens = [t for t in lexer.tokenize() if t.type not in (TokenType.EOF, TokenType.SEMICOLON)]

        str_tok = next(t for t in tokens if t.type == TokenType.STRING)
        self.assertIn("\t", str_tok.value)
        self.assertIn("\n", str_tok.value)
        self.assertIn("\a", str_tok.value)
        self.assertIn("\b", str_tok.value)
        self.assertIn("\f", str_tok.value)
        self.assertIn("\r", str_tok.value)
        self.assertIn("\v", str_tok.value)
        self.assertIn('"', str_tok.value)
        self.assertIn("\\", str_tok.value)
        self.assertIn("\0", str_tok.value)
        self.assertIn("A", str_tok.value)  # \x41
        self.assertIn("B", str_tok.value)  # \102

        char_tokens = [t for t in tokens if t.type == TokenType.CHAR]
        self.assertEqual(char_tokens[0].value, "\n")
        self.assertEqual(char_tokens[1].value, "C")  # \x43

    def test_semantic_float_types(self):
        source = """
        let f: float = 3.14f;
        let d: double = 2.71828;
        let widened: double = f;
        let from_int: float = 42;
        let res: double = d + f;
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        self.assertIn("res", analyzer.global_scope.symbols)
        self.assertEqual(analyzer.global_scope.resolve("res").type.name, "double")
        self.assertEqual(analyzer.global_scope.resolve("from_int").type.name, "float")

    def test_vm_floating_point_math(self):
        source = """
        fn main() -> double {
            let a: double = 10.5;
            let b: double = 2.5;
            let sum: double = a + b;
            let diff: double = a - b;
            let prod: double = a * b;
            let quot: double = a / b;
            return quot;
        }
        """
        ast = Parser(Lexer(source).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        ir = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir)
        res = vm.run("main")
        self.assertAlmostEqual(res, 4.2)
    def test_vm_printf_format_specifiers(self):
        source = r"""
        fn main() -> void {
            let n: int = 42;
            let pi: double = 3.14159265;
            let ch: char = 'Z';
            let flag: bool = true;
            let hex_val: int = 255;
            printf("Int: %d, Long: %ld, Pi2: %.2f, Char: %c, Bool: %b, Hex: %x, Oct: %o, Percent: %%\n",
                   n, n, pi, ch, flag, hex_val, 64);
        }
        """
        ast = Parser(Lexer(source).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        ir = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir)
        vm.run("main")
        self.assertTrue(len(vm.output_log) > 0)
        expected = "Int: 42, Long: 42, Pi2: 3.14, Char: Z, Bool: true, Hex: ff, Oct: 100, Percent: %\n"
        self.assertEqual(vm.output_log[0], expected)

    def test_c_codegen_and_compilation(self):
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No C compiler (gcc/clang) found for integration test")

        source = r"""
        fn main() -> int {
            let x: int = 100;
            let f: float = 3.5f;
            let d: double = 1.25;
            let is_ok: bool = true;
            let msg: string = "All systems operational";
            printf("Status: %s (code %d) [flag: %b]\n", msg, x, is_ok);
            printf("Float: %.1f, Double: %.2f\n", f, d);
            return 0;
        }
        """
        ast = Parser(Lexer(source).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        ir = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir)

        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "test.c"
            bin_name = "test.exe" if shutil.which("gcc") and ".exe" in (shutil.which("gcc") or "") else "test_bin"
            exe_file = Path(tmp_dir) / bin_name

            c_file.write_text(c_code, encoding="utf-8")
            comp_res = CCodeGen.compile_to_binary(c_file, exe_file)
            self.assertEqual(comp_res.returncode, 0, f"Compilation failed: {comp_res.stderr}\nCode:\n{c_code}")

            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True)
            self.assertEqual(run_res.returncode, 0)
            self.assertIn("Status: All systems operational (code 100) [flag: true]", run_res.stdout)
            self.assertIn("Float: 3.5, Double: 1.25", run_res.stdout)


if __name__ == "__main__":
    unittest.main()
