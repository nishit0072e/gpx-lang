"""
Unit and integration tests for GPX multi-file module import system and namespacing.
"""

import unittest
import tempfile
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.module import ModuleManager, ModuleError
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen


class TestModuleSystem(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_namespaced_import_functions_and_constants(self):
        math_code = """
const PI: double = 3.14159;
fn add(a: int, b: int) -> int { return a + b; }
fn square(n: int) -> int { return n * n; }
"""
        (self.dir_path / "my_math.gpx").write_text(math_code, encoding="utf-8")

        main_code = """
import "my_math.gpx" as math;

fn main() -> int {
    let s = math.add(10, 20);
    let sq = math.square(5);
    return s + sq;
}
"""
        main_path = self.dir_path / "main.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 55)

    def test_scope_access_operator(self):
        utils_code = """
fn double_val(x: int) -> int { return x * 2; }
"""
        (self.dir_path / "utils.gpx").write_text(utils_code, encoding="utf-8")

        main_code = """
import "utils.gpx" as u;

fn main() -> int {
    return u::double_val(21);
}
"""
        main_path = self.dir_path / "main_scope.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 42)

    def test_selective_from_import(self):
        calc_code = """
fn mul(a: int, b: int) -> int { return a * b; }
fn sub(a: int, b: int) -> int { return a - b; }
"""
        (self.dir_path / "calc.gpx").write_text(calc_code, encoding="utf-8")

        main_code = """
from "calc.gpx" import mul, sub as minus;

fn main() -> int {
    let m = mul(6, 7);
    let s = minus(50, 8);
    return m + s;
}
"""
        main_path = self.dir_path / "main_from.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 84)

    def test_module_structs_and_receiver_methods(self):
        geom_code = """
struct Vec2 {
    x: double,
    y: double,
}

fn (v: *Vec2) magnitude_sq() -> double {
    return v->x * v->x + v->y * v->y;
}
"""
        (self.dir_path / "geom.gpx").write_text(geom_code, encoding="utf-8")

        main_code = """
import "geom.gpx" as geom;

fn main() -> int {
    let v = geom.Vec2 { x: 3.0, y: 4.0 };
    let m = v.magnitude_sq();
    if m == 25.0 {
        return 1;
    }
    return 0;
}
"""
        main_path = self.dir_path / "main_geom.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 1)

    def test_multi_module_collision_freedom(self):
        a_code = "fn compute() -> int { return 100; }"
        b_code = "fn compute() -> int { return 200; }"
        (self.dir_path / "mod_a.gpx").write_text(a_code, encoding="utf-8")
        (self.dir_path / "mod_b.gpx").write_text(b_code, encoding="utf-8")

        main_code = """
import "mod_a.gpx" as a;
import "mod_b.gpx" as b;

fn compute() -> int { return 300; }

fn main() -> int {
    return a.compute() + b.compute() + compute();
}
"""
        main_path = self.dir_path / "main_coll.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 600)

    def test_circular_dependency_detected(self):
        (self.dir_path / "circ_a.gpx").write_text('import "circ_b.gpx" as b;\nfn a() -> int { return 1; }', encoding="utf-8")
        (self.dir_path / "circ_b.gpx").write_text('import "circ_a.gpx" as a;\nfn b() -> int { return 2; }', encoding="utf-8")

        main_code = 'import "circ_a.gpx" as a;\nfn main() -> int { return 0; }'
        main_path = self.dir_path / "main_circ.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(ModuleError) as ctx:
            ModuleManager().link(ast, source_file=main_path)
        self.assertIn("Circular module dependency detected", str(ctx.exception))

    def test_transitive_nested_imports(self):
        (self.dir_path / "core.gpx").write_text("fn base_val() -> int { return 50; }", encoding="utf-8")
        (self.dir_path / "middle.gpx").write_text('import "core.gpx" as c;\nfn middle_val() -> int { return c.base_val() * 2; }', encoding="utf-8")

        main_code = """
import "middle.gpx" as m;

fn main() -> int {
    return m.middle_val();
}
"""
        main_path = self.dir_path / "main_nested.gpx"
        main_path.write_text(main_code, encoding="utf-8")

        tokens = Lexer(main_code).tokenize()
        ast = Parser(tokens).parse()
        linked = ModuleManager().link(ast, source_file=main_path)
        SemanticAnalyzer().analyze(linked)

        ir_mod = IRGenerator().generate(linked)
        vm = IRVirtualMachine(ir_mod)
        res = vm.run("main")
        self.assertEqual(res, 100)


if __name__ == "__main__":
    unittest.main()

