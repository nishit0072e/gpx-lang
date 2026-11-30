import unittest
import os
import sys
import subprocess
import tempfile
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.optimizer import IROptimizer
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.preprocessor import Preprocessor


class TestV080SystemsAndMath(unittest.TestCase):
    def run_gpx(self, source_code: str) -> list:
        prep = Preprocessor()
        expanded = prep.process(source_code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        opt_mod = IROptimizer().optimize(ir_mod)
        vm = IRVirtualMachine(opt_mod)
        vm.run()
        return vm.output_log

    def compile_and_run_native(self, source_code: str) -> str:
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No C compiler detected on host system.")
        prep = Preprocessor()
        expanded = prep.process(source_code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        opt_mod = IROptimizer().optimize(ir_mod)
        c_code = CCodeGen().generate(opt_mod)

        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "prog.c"
            c_file.write_text(c_code, encoding="utf-8")
            bin_ext = ".exe" if sys.platform == "win32" else ""
            out_bin = Path(tmp_dir) / f"prog{bin_ext}"
            res = CCodeGen.compile_to_binary(c_file, out_bin)
            self.assertEqual(res.returncode, 0, f"Compilation failed: {res.stderr}\nCode:\n{c_code}")
            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=5)
            self.assertEqual(run_res.returncode, 0, f"Execution failed: {run_res.stderr}")
            return run_res.stdout.strip()

    # -------------------------------------------------------------------------
    # 1. Bitwise Operators
    # -------------------------------------------------------------------------
    def test_bitwise_operations_vm(self):
        code = """
        fn main() {
            let a: int = 12; // 0b1100
            let b: int = 10; // 0b1010
            print(a & b); // 0b1000 = 8
            print(a | b); // 0b1110 = 14
            print(a ^ b); // 0b0110 = 6
            print(~0);    // -1
            print(1 << 4); // 16
            print(32 >> 2); // 8
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["8", "14", "6", "-1", "16", "8"])

    def test_bitwise_native(self):
        code = """
        fn main() {
            let a: int = 170; // 0xAA
            let b: int = 85;  // 0x55
            printf("%d %d %d\\n", a & b, a | b, a ^ b);
        }
        """
        out = self.compile_and_run_native(code)
        self.assertEqual(out, "0 255 255")

    # -------------------------------------------------------------------------
    # 2. Compile-Time Constants
    # -------------------------------------------------------------------------
    def test_const_declaration(self):
        code = """
        const MAX_USERS: int = 100;
        const APP_NAME: string = "GPX";
        fn main() {
            const LOCAL_CONST: int = 42;
            print(MAX_USERS);
            print(APP_NAME);
            print(LOCAL_CONST);
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["100", "GPX", "42"])

    def test_const_reassignment_fails(self):
        code = """
        const RATE: int = 5;
        fn main() {
            RATE = 10;
        }
        """
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().analyze(ast)
        self.assertIn("Cannot assign to constant", str(ctx.exception))

    # -------------------------------------------------------------------------
    # 3. Enumerations
    # -------------------------------------------------------------------------
    def test_enum_declaration_and_scope_access(self):
        code = """
        enum Color {
            Red,
            Green,
            Blue = 10,
            Yellow
        }

        fn main() {
            let r: int = Color::Red;
            let g: int = Color::Green;
            let b: int = Color::Blue;
            let y: int = Color::Yellow;
            print(r);
            print(g);
            print(b);
            print(y);
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["0", "1", "10", "11"])

    def test_enum_direct_variant_access(self):
        code = """
        enum Status {
            Pending = 100,
            Approved,
            Rejected = 400
        }

        fn main() {
            print(Pending);
            print(Approved);
            print(Rejected);
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["100", "101", "400"])

    def test_enum_native(self):
        code = """
        enum Direction {
            North = 1,
            East,
            South,
            West
        }

        fn main() {
            printf("%d %d\\n", Direction::North, Direction::West);
        }
        """
        out = self.compile_and_run_native(code)
        self.assertEqual(out, "1 4")

    # -------------------------------------------------------------------------
    # 4. Multi-Branch Control Flow: switch / case / default
    # -------------------------------------------------------------------------
    def test_switch_basic_and_break(self):
        code = """
        fn check_code(c: int): string {
            let res: string = "unknown";
            switch (c) {
                case 1:
                    res = "one";
                    break;
                case 2:
                    res = "two";
                    break;
                case 3:
                    res = "three";
                    break;
                default:
                    res = "other";
                    break;
            }
            return res;
        }

        fn main() {
            print(check_code(1));
            print(check_code(2));
            print(check_code(3));
            print(check_code(99));
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["one", "two", "three", "other"])

    def test_switch_fallthrough(self):
        code = """
        fn main() {
            let val: int = 1;
            let count: int = 0;
            switch (val) {
                case 1:
                    count = count + 10;
                case 2:
                    count = count + 20;
                    break;
                case 3:
                    count = count + 30;
                    break;
            }
            print(count);
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["30"])

    def test_switch_with_enum(self):
        code = """
        enum HttpCode {
            Ok = 200,
            NotFound = 404,
            InternalError = 500
        }

        fn get_status_msg(code: int): string {
            let msg: string = "Unknown";
            switch (code) {
                case HttpCode::Ok:
                    msg = "Success";
                    break;
                case HttpCode::NotFound:
                    msg = "Not Found";
                    break;
                case HttpCode::InternalError:
                    msg = "Server Error";
                    break;
                default:
                    msg = "Other";
                    break;
            }
            return msg;
        }

        fn main() {
            print(get_status_msg(HttpCode::Ok));
            print(get_status_msg(HttpCode::NotFound));
            print(get_status_msg(HttpCode::InternalError));
            print(get_status_msg(123));
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs, ["Success", "Not Found", "Server Error", "Other"])

    def test_switch_native(self):
        code = """
        fn main() {
            let x: int = 2;
            let res: int = 0;
            switch (x) {
                case 1:
                    res = 100;
                    break;
                case 2:
                    res = 200;
                    break;
                default:
                    res = -1;
                    break;
            }
            printf("res: %d\\n", res);
        }
        """
        out = self.compile_and_run_native(code)
        self.assertEqual(out, "res: 200")

    # -------------------------------------------------------------------------
    # 5. Standard Math Library Header (<math.gpx>)
    # -------------------------------------------------------------------------
    def test_math_library_vm(self):
        code = """
        #include <math.gpx>

        fn main() {
            print(PI > 3.14);
            print(E > 2.71);
            print(sqrt(16.0));
            print(pow(2.0, 3.0));
            print(abs(-42));
            print(fabs(-3.5));
            print(floor(3.9));
            print(ceil(3.1));
            print(round(3.6));
            print(min(10.5, 20.2));
            print(max(10.5, 20.2));
        }
        """
        logs = self.run_gpx(code)
        self.assertEqual(logs[0], "true")
        self.assertEqual(logs[1], "true")
        self.assertEqual(logs[2], "4.0")
        self.assertEqual(logs[3], "8.0")
        self.assertEqual(logs[4], "42")
        self.assertEqual(logs[5], "3.5")
        self.assertEqual(logs[6], "3.0")
        self.assertEqual(logs[7], "4.0")
        self.assertEqual(logs[8], "4.0")
        self.assertEqual(logs[9], "10.5")
        self.assertEqual(logs[10], "20.2")

    def test_math_library_native(self):
        code = """
        #include <math.gpx>

        fn main() {
            let s: double = sqrt(49.0);
            let p: double = pow(3.0, 2.0);
            let mn: double = min(1.5, 2.5);
            let mx: double = max(1.5, 2.5);
            printf("%.1f %.1f %.1f %.1f\\n", s, p, mn, mx);
        }
        """
        out = self.compile_and_run_native(code)
        self.assertEqual(out, "7.0 9.0 1.5 2.5")

    def test_math_missing_header_diagnostic(self):
        code = """
        fn main() {
            let x: double = sqrt(16.0);
        }
        """
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().analyze(ast)
        self.assertIn("Standard math operations require '#include <math.gpx>'", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
