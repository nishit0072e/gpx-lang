"""
Tests for newly added standard libraries in GPX:
1. <time.gpx>: time_now_ms, time_now_sec, sleep_ms, Stopwatch struct
2. <random.gpx>: RNG struct, next, rand_int, rand_float, rand_bool, rand_choice
3. <test.gpx>: TestSuite struct, assert_true, assert_false, assert_eq, assert_str_eq, summary
4. <path.gpx>: path_join, path_basename, path_dirname, path_extension
5. <env.gpx>: env_get, env_os_name, exit_process
"""

import unittest
from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen


class TestStdlibNew(unittest.TestCase):
    def run_gpx(self, code: str):
        prep = Preprocessor()
        expanded = prep.process(code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        ir = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir)
        ret = vm.run()
        return ret, vm.output_log

    def test_time_and_stopwatch(self):
        code = """
        #include <time.gpx>

        fn main() -> int {
            let t1 = time_now_ms();
            let sw = Stopwatch::start();
            let sec = time_now_sec();
            let elapsed = sw.elapsed_ms();
            if t1 > 0 && sec > 0 && elapsed >= 0 {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self.run_gpx(code)
        self.assertEqual(ret, 1)

    def test_random(self):
        code = """
        #include <random.gpx>

        fn main() -> int {
            let rng = RNG::new(12345);
            let a = rng.rand_int(10, 50);
            let b = rng.rand_int(10, 50);
            let f = rng.rand_float();
            if (a >= 10 && a <= 50) && (b >= 10 && b <= 50) && (f >= 0.0 && f <= 1.0) {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self.run_gpx(code)
        self.assertEqual(ret, 1)

    def test_path_utilities(self):
        code = """
        #include <path.gpx>

        fn main() -> int {
            let joined = path_join("src", "main.gpx");
            let bname = path_basename(joined);
            let dname = path_dirname(joined);
            let ext = path_extension(joined);

            if (str_cmp(joined, "src/main.gpx") == 0) &&
               (str_cmp(bname, "main.gpx") == 0) &&
               (str_cmp(dname, "src") == 0) &&
               (str_cmp(ext, ".gpx") == 0) {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self.run_gpx(code)
        self.assertEqual(ret, 1)

    def test_env_utilities(self):
        code = """
        #include <env.gpx>
        #include <string.gpx>

        fn main() -> int {
            let os = env_os_name();
            let len = strlen(os);
            if len > 0 {
                return 1;
            }
            return 0;
        }
        """
        ret, _ = self.run_gpx(code)
        self.assertEqual(ret, 1)

    def test_assertion_framework(self):
        code = """
        #include <test.gpx>

        fn main() -> int {
            let suite = TestSuite::new();
            suite.assert_true(true, "true_check");
            suite.assert_false(false, "false_check");
            suite.assert_eq(42, 42, "eq_check");
            suite.assert_str_eq("hello", "hello", "str_check");
            return suite.summary();
        }
        """
        ret, logs = self.run_gpx(code)
        self.assertEqual(ret, 0)
        self.assertTrue(any("[PASS] true_check" in log for log in logs))
        self.assertTrue(any("4 passed, 0 failed" in log for log in logs))

    def test_c_backend_generation_new_stdlib(self):
        code = """
        #include <time.gpx>
        #include <env.gpx>

        fn main() -> int {
            let ms = time_now_ms();
            let os = env_os_name();
            return 0;
        }
        """
        prep = Preprocessor()
        expanded = prep.process(code)
        ast = Parser(Lexer(expanded).tokenize()).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        ir = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir)
        self.assertIn("gpx_time_now_ms", c_code)
        self.assertIn("gpx_env_os_name", c_code)


if __name__ == "__main__":
    unittest.main()
