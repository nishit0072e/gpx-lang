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


class TestOOPMethodsAndConstructors(unittest.TestCase):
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
            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=10)
            self.assertEqual(run_res.returncode, 0, f"Execution failed: {run_res.stderr}")
            return run_res.stdout.strip()

    def test_vector2_methods_and_constructor(self):
        code = """
        struct Vector2 {
            x: float,
            y: float
        }

        fn Vector2::new(x: float, y: float) -> Vector2 {
            return Vector2 { x: x, y: y };
        }

        fn (self: *Vector2) scale(factor: float) {
            self->x = self->x * factor;
            self->y = self->y * factor;
        }

        fn (self: *Vector2) length_squared() -> float {
            return self->x * self->x + self->y * self->y;
        }

        let v = Vector2::new(3.0, 4.0);
        print("Len Sq:", v.length_squared() as int);
        v.scale(2.0);
        print("Scaled Len Sq:", v.length_squared() as int);
        """
        expected = [
            "Len Sq: 25",
            "Scaled Len Sq: 100"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    def test_pointer_receiver_and_chaining(self):
        code = """
        #include <memory.gpx>

        struct Counter {
            count: int
        }

        fn (self: *Counter) inc() {
            self->count = self->count + 1;
        }

        fn (self: *Counter) add(n: int) {
            self->count = self->count + n;
        }

        fn (self: *Counter) get() -> int {
            return self->count;
        }

        let c: *Counter = malloc(sizeof(Counter));
        c->count = 10;
        c->inc();
        c->add(5);
        print("Count:", c->get());
        free(c);
        """
        expected = [
            "Count: 16"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    def test_value_receiver(self):
        code = """
        struct Rectangle {
            width: int,
            height: int
        }

        fn Rectangle::new(w: int, h: int) -> Rectangle {
            return Rectangle { width: w, height: h };
        }

        fn (self: Rectangle) area() -> int {
            return self.width * self.height;
        }

        fn (self: Rectangle) perimeter() -> int {
            return 2 * (self.width + self.height);
        }

        let r = Rectangle::new(10, 5);
        print("Area:", r.area());
        print("Perimeter:", r.perimeter());
        """
        expected = [
            "Area: 50",
            "Perimeter: 30"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    def test_receiver_error_on_unknown_method(self):
        code = """
        struct Foo {
            x: int
        }
        let f = Foo { x: 1 };
        f.non_existent();
        """
        with self.assertRaises(SemanticError):
            self.run_gpx(code)


if __name__ == "__main__":
    unittest.main()
