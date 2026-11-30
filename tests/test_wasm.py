"""
Unit and Integration Tests for GPX WebAssembly (WASM & WAT) Backend.
"""

import unittest
import shutil
import subprocess
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.optimizer import IROptimizer
from compiler.backends.codegen_wasm import WASMCodeGen


def compile_gpx_to_wasm(source: str):
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    SemanticAnalyzer().analyze(ast)
    raw_ir = IRGenerator().generate(ast)
    opt_ir = IROptimizer().optimize(raw_ir)
    codegen = WASMCodeGen()
    wasm_bytes = codegen.generate_wasm(opt_ir)
    wat_text = codegen.generate_wat(opt_ir)
    return codegen, wasm_bytes, wat_text


class TestWasmBackend(unittest.TestCase):
    def setUp(self):
        self.node_available = bool(
            shutil.which("node") or Path(r"C:\Program Files\nodejs\node.exe").exists()
        )

    def test_wasm_binary_structure(self):
        src = """
        fn main() -> int {
            return 42;
        }
        """
        codegen, wasm_bytes, wat_text = compile_gpx_to_wasm(src)
        self.assertTrue(wasm_bytes.startswith(b"\x00asm\x01\x00\x00\x00"))
        self.assertIn("(module", wat_text)
        self.assertIn('(export "main")', wat_text)

    def test_wasm_arithmetic(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        fn main() -> int {
            let x: int = 15;
            let y: int = 25;
            let z: int = (x + y) * 2 - 10;
            return z;
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 70)  # (15 + 25) * 2 - 10 = 80 - 10 = 70

    def test_wasm_branching_and_while_loop(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        fn main() -> int {
            let sum: int = 0;
            let i: int = 1;
            while i <= 10 {
                sum = sum + i;
                i = i + 1;
            }
            return sum;
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 55)

    def test_wasm_repeat_loop(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        fn main() -> int {
            let count: int = 0;
            repeat (6) {
                count = count + 5;
            }
            return count;
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 30)

    def test_wasm_recursion_fibonacci(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        fn fib(n: int) -> int {
            if n <= 1 {
                return n;
            }
            return fib(n - 1) + fib(n - 2);
        }

        fn main() -> int {
            return fib(8);
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 21)

    def test_wasm_struct_fields(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        struct Point {
            x: int,
            y: int
        }

        fn main() -> int {
            let p = Point { x: 30, y: 12 };
            return p.x + p.y;
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 42)

    def test_wasm_receiver_method(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        struct Accumulator {
            total: int
        }

        fn (acc: Accumulator) add(v: int) -> int {
            acc.total = acc.total + v;
            return acc.total;
        }

        fn main() -> int {
            let acc = Accumulator { total: 100 };
            acc.add(25);
            return acc.add(15);
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 140)

    def test_wasm_string_printing(self):
        if not self.node_available:
            self.skipTest("Node.js runtime not found.")
        src = """
        fn main() -> int {
            print("WASM Online");
            return 0;
        }
        """
        codegen, wasm_bytes, _ = compile_gpx_to_wasm(src)
        code, out = codegen.run_node(wasm_bytes)
        self.assertEqual(code, 0)
        self.assertIn("WASM Online", out)

    def test_wasm_wat_output_format(self):
        src = """
        fn square(n: int) -> int {
            return n * n;
        }
        fn main() -> int {
            return square(5);
        }
        """
        _, _, wat_text = compile_gpx_to_wasm(src)
        self.assertIn("(module", wat_text)
        self.assertIn('(import "env" "print_i32"', wat_text)
        self.assertIn('(memory (export "memory") 1)', wat_text)
        self.assertIn("(func $square", wat_text)
        self.assertIn("(func $main", wat_text)


if __name__ == "__main__":
    unittest.main()

