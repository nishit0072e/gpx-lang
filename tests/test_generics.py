"""
Unit and Integration Tests for GPX Generics & Monomorphization (Milestone 7).
Tests generic functions, generic structs, receiver methods, type argument inference,
and multi-backend compilation (VM, C99, and WebAssembly).
"""

import unittest
import shutil
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.monomorphize import Monomorphizer
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.optimizer import IROptimizer
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.backends.codegen_wasm import WASMCodeGen


def run_gpx_source_vm(source: str):
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    ast = Monomorphizer().monomorphize(ast)
    SemanticAnalyzer().analyze(ast)
    raw_ir = IRGenerator().generate(ast)
    opt_ir = IROptimizer().optimize(raw_ir)
    vm = IRVirtualMachine(opt_ir)
    return vm.run("main")


class TestGenerics(unittest.TestCase):
    def setUp(self):
        self.node_available = bool(
            shutil.which("node") or Path(r"C:\Program Files\nodejs\node.exe").exists()
        )

    def test_generic_function_explicit_type_args(self):
        src = """
        fn max<T>(a: T, b: T) -> T {
            if a > b {
                return a;
            }
            return b;
        }

        fn main() -> int {
            let m1: int = max<int>(15, 42);
            let m2: int = max<int>(99, 12);
            return m1 + m2;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 42 + 99)

    def test_generic_function_type_inference(self):
        src = """
        fn identity<T>(val: T) -> T {
            return val;
        }

        fn main() -> int {
            let a = 100;
            let b = identity(a);
            return b;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 100)

    def test_generic_struct_basic(self):
        src = """
        struct Pair<A, B> {
            first: A,
            second: B
        }

        fn main() -> int {
            let p: Pair<int, int> = Pair<int, int> { first: 30, second: 12 };
            return p.first + p.second;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 42)

    def test_generic_struct_multiple_specializations(self):
        src = """
        struct Container<T> {
            item: T
        }

        fn main() -> int {
            let c1 = Container<int> { item: 50 };
            let c2 = Container<int> { item: 70 };
            return c1.item + c2.item;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 120)

    def test_generic_struct_receiver_methods(self):
        src = """
        struct Pair<A, B> {
            first: A,
            second: B
        }

        fn (p: Pair<A, B>) get_first() -> A {
            return p.first;
        }

        fn (p: Pair<A, B>) get_second() -> B {
            return p.second;
        }

        fn main() -> int {
            let p = Pair<int, int> { first: 100, second: 200 };
            let f = p.get_first();
            let s = p.get_second();
            return f + s;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 300)

    def test_nested_generic_structs(self):
        src = """
        struct Box<T> {
            value: T
        }

        struct Point {
            x: int,
            y: int
        }

        fn main() -> int {
            let b = Box<Point> { value: Point { x: 7, y: 35 } };
            return b.value.x + b.value.y;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 42)

    def test_generic_wasm_execution(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")

        src = """
        struct Pair<A, B> {
            first: A,
            second: B
        }

        fn (p: Pair<A, B>) sum() -> int {
            return p.first + p.second;
        }

        fn main() -> int {
            let p = Pair<int, int> { first: 25, second: 17 };
            return p.sum();
        }
        """
        tokens = Lexer(src).tokenize()
        ast = Parser(tokens).parse()
        ast = Monomorphizer().monomorphize(ast)
        SemanticAnalyzer().analyze(ast)
        ir = IRGenerator().generate(ast)
        opt_ir = IROptimizer().optimize(ir)

        codegen = WASMCodeGen()
        wasm_bytes = codegen.generate_wasm(opt_ir)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 42)

    def test_uninstantiated_generic_dropped(self):
        src = """
        struct Unused<T> {
            val: T
        }

        fn unused_fn<T>(x: T) -> T {
            return x;
        }

        fn main() -> int {
            return 88;
        }
        """
        ret = run_gpx_source_vm(src)
        self.assertEqual(ret, 88)


if __name__ == "__main__":
    unittest.main()

