"""
Tests for Advanced OOP features in GPX:
1. Associated static functions and constructors (Type::new and Type.new)
2. Struct composition / inheritance forwarding (embedded fields and methods)
3. Automatic pointer receiver dereferencing for member access and assignment
"""

import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.backends.codegen_wasm import WASMCodeGen


class TestOOPAdvanced(unittest.TestCase):
    def run_vm(self, code: str):
        ast = Parser(Lexer(code).tokenize()).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        ir = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir)
        return vm.run()

    def test_constructor_colon_colon(self):
        code = """
        struct Point {
            x: int,
            y: int
        }

        fn Point::new(x: int, y: int) -> Point {
            return Point { x: x, y: y };
        }

        fn main() -> int {
            let p = Point::new(10, 20);
            return p.x + p.y;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 30)

    def test_constructor_dot(self):
        code = """
        struct Point {
            x: int,
            y: int
        }

        fn Point.new(x: int, y: int) -> Point {
            return Point { x: x, y: y };
        }

        fn main() -> int {
            let p = Point.new(15, 35);
            return p.x + p.y;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 50)

    def test_struct_composition_field_forwarding(self):
        code = """
        struct Base {
            id: int,
            score: int
        }

        struct Player {
            base: Base,
            lives: int
        }

        fn main() -> int {
            let p = Player {
                base: Base { id: 101, score: 500 },
                lives: 3
            };
            return p.score + p.lives;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 503)

    def test_struct_composition_method_forwarding(self):
        code = """
        struct Shape {
            x: int,
            y: int
        }

        fn Shape.move(self: *Shape, dx: int, dy: int) {
            self.x = self.x + dx;
            self.y = self.y + dy;
        }

        struct Circle {
            shape: Shape,
            radius: int
        }

        fn Circle::new(x: int, y: int, r: int) -> Circle {
            return Circle {
                shape: Shape { x: x, y: y },
                radius: r
            };
        }

        fn main() -> int {
            let c = Circle::new(10, 20, 5);
            c.move(5, 10);
            return c.x * 100 + c.y;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 1530)

    def test_pointer_receiver_auto_deref(self):
        code = """
        struct Point {
            x: int,
            y: int
        }

        fn Point.add(self: *Point, v: int) {
            self.x = self.x + v;
            self.y = self.y + v;
        }

        fn main() -> int {
            let pt = Point { x: 5, y: 15 };
            let p: *Point = &pt;
            p.add(10);
            p.x = p.x + 2;
            return p.x + p.y;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 42)

    def test_composition_member_assignment(self):
        code = """
        struct Dimensions {
            w: int,
            h: int
        }

        struct Box {
            dim: Dimensions,
            weight: int
        }

        fn main() -> int {
            let b = Box {
                dim: Dimensions { w: 10, h: 20 },
                weight: 5
            };
            b.w = 50;
            return b.w * b.h;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 1000)

    def test_backend_parity_c_and_wasm(self):
        code = """
        struct Shape {
            x: int,
            y: int
        }

        fn Shape.move(self: *Shape, dx: int, dy: int) {
            self.x = self.x + dx;
            self.y = self.y + dy;
        }

        struct Circle {
            shape: Shape,
            radius: int
        }

        fn Circle::new(x: int, y: int, r: int) -> Circle {
            return Circle {
                shape: Shape { x: x, y: y },
                radius: r
            };
        }

        fn main() -> int {
            let c = Circle::new(10, 20, 5);
            c.move(10, 10);
            return c.x + c.y;
        }
        """
        ast = Parser(Lexer(code).tokenize()).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        ir = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir)
        wat = WASMCodeGen().generate(ir)
        self.assertIn("Circle_new", c_code)
        self.assertIn("Shape_move", c_code)
        self.assertIn("Circle_new", wat)
        self.assertIn("Shape_move", wat)


if __name__ == "__main__":
    unittest.main()
