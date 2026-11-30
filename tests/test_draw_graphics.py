"""
Tests for GPX 2D Turtle / Canvas Graphics Module (<draw.gpx>).
Tests both IR Virtual Machine rasterizer / SVG generator and native C codegen execution.
"""

import unittest
import tempfile
import os
import subprocess
from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen


class TestDrawGraphics(unittest.TestCase):
    def run_vm(self, code: str) -> IRVirtualMachine:
        preprocessed = Preprocessor().process(code)
        tokens = Lexer(preprocessed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir_mod)
        vm.run()
        return vm

    def compile_and_run_native(self, code: str) -> str:
        preprocessed = Preprocessor().process(code)
        tokens = Lexer(preprocessed).tokenize()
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

    def test_draw_turtle_navigation_vm(self):
        code = """
        #include <draw.gpx>

        draw_init(200, 200)
        draw_set_pen(255, 0, 0, 2)
        draw_goto(100.0, 100.0)
        draw_forward(50.0)
        draw_right(90.0)
        draw_forward(50.0)
        print("X:", draw_get_x(), "Y:", draw_get_y(), "Angle:", draw_get_angle())
        """
        vm = self.run_vm(code)
        self.assertEqual(vm.output_log, ["X: 150.0 Y: 150.0 Angle: 90.0"])

    def test_draw_turtle_shapes_c_codegen(self):
        with tempfile.NamedTemporaryFile(suffix=".ppm", delete=False) as f_ppm:
            ppm_path = f_ppm.name.replace("\\", "/")
        with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as f_svg:
            svg_path = f_svg.name.replace("\\", "/")

        try:
            code = f"""
            #include <draw.gpx>

            fn main() -> int {{
                draw_init(100, 100)
                draw_clear(255, 255, 255)
                draw_set_pen(0, 0, 255, 1)
                draw_rect(10, 10, 40, 40, 1)
                draw_circle(70, 70, 20, 0)
                draw_render_ppm("{ppm_path}")
                draw_render_svg("{svg_path}")
                print("Graphics generated successfully")
                return 0
            }}
            """
            out = self.compile_and_run_native(code)
            self.assertIn("Graphics generated successfully", out)
            self.assertTrue(os.path.exists(ppm_path))
            self.assertGreater(os.path.getsize(ppm_path), 100)
            self.assertTrue(os.path.exists(svg_path))
            with open(svg_path, "r", encoding="utf-8") as svg_f:
                content = svg_f.read()
                self.assertIn("<svg", content)
                self.assertIn("<rect", content)
                self.assertIn("<circle", content)
        finally:
            if os.path.exists(ppm_path):
                os.remove(ppm_path)
            if os.path.exists(svg_path):
                os.remove(svg_path)

    def test_draw_beginner_repeat_star(self):
        code = """
        #include <draw.gpx>

        draw_init(300, 300)
        draw_clear(0, 0, 0)
        draw_set_pen(255, 215, 0, 2)
        draw_goto(150.0, 150.0)

        repeat 5 {
            draw_forward(80.0)
            draw_right(144.0)
        }

        print("Star drawn! Turtle angle:", draw_get_angle())
        """
        vm = self.run_vm(code)
        self.assertEqual(vm.output_log, ["Star drawn! Turtle angle: 0.0"])


if __name__ == "__main__":
    unittest.main()
