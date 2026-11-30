"""
Tests for GPX Friendly / Dual-Audience Syntax:
- Automatic Semicolon Insertion (ASI) on newlines
- Parenthesis-free control flow: if, while, when (switch)
- Friendly keyword synonyms: and, or, not, repeat, when
- Variadic multi-argument print(a, b, c, ...)
- Scripting without boilerplate fn main()
"""

import unittest
import tempfile
import os
import subprocess
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen


class TestFriendlySyntax(unittest.TestCase):
    def run_vm(self, code: str) -> list[str]:
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir_mod)
        vm.run()
        return vm.output_log

    def compile_and_run_native(self, code: str) -> str:
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir_mod)

        with tempfile.NamedTemporaryFile(suffix=".c", delete=False, mode="w", encoding="utf-8") as f:
            f.write(c_code)
            c_path = f.name

        exe_path = c_path.replace(".c", ".exe" if os.name == "nt" else "")
        try:
            compile_res = subprocess.run(["gcc", c_path, "-o", exe_path, "-lm"], capture_output=True, text=True)
            self.assertEqual(compile_res.returncode, 0, f"Compilation failed: {compile_res.stderr}")

            run_res = subprocess.run([exe_path], capture_output=True, text=True)
            self.assertEqual(run_res.returncode, 0, f"Execution failed: {run_res.stderr}")
            return run_res.stdout
        finally:
            if os.path.exists(c_path):
                os.remove(c_path)
            if os.path.exists(exe_path):
                os.remove(exe_path)

    def test_asi_semicolon_free(self):
        code = """
        let x = 10
        let y = 20
        let sum = x + y
        print(sum)
        """
        logs = self.run_vm(code)
        self.assertEqual(logs, ["30"])

    def test_variadic_print_vm(self):
        code = """
        let name = "Alex"
        let score = 98
        let passed = true
        print("Student:", name, "Score:", score, "Passed:", passed)
        """
        logs = self.run_vm(code)
        self.assertEqual(logs, ["Student: Alex Score: 98 Passed: true"])

    def test_repeat_loop_vm(self):
        code = """
        let count = 0
        repeat 4 {
            count = count + 5
        }
        print(count)
        """
        logs = self.run_vm(code)
        self.assertEqual(logs, ["20"])

    def test_friendly_logical_keywords(self):
        code = """
        let sunny = true
        let warm = true
        let raining = false

        if sunny and warm {
            print("Great day for play!")
        }
        if raining or not sunny {
            print("Stay inside")
        } else {
            print("Go outside!")
        }
        """
        logs = self.run_vm(code)
        self.assertEqual(logs, ["Great day for play!", "Go outside!"])

    def test_when_statement_vm(self):
        code = """
        let fruit_code = 2
        when fruit_code {
            case 1:
                print("Apple")
                break
            case 2:
                print("Banana")
                break
            default:
                print("Other fruit")
        }
        """
        logs = self.run_vm(code)
        self.assertEqual(logs, ["Banana"])

    def test_native_c_friendly_syntax(self):
        code = """
        fn main() {
            let hero = "Kai"
            let level = 5
            print("Hero:", hero, "Level:", level)
            repeat 3 {
                print("Level up!")
            }
        }
        """
        stdout = self.compile_and_run_native(code)
        expected = "Hero: Kai Level: 5\nLevel up!\nLevel up!\nLevel up!\n"
        self.assertEqual(stdout.replace("\r\n", "\n"), expected)


if __name__ == "__main__":
    unittest.main()
