"""
Unit Tests for GPX VEGA RISC-V Bare-Metal SDK and Toolchain Integration.
"""

import unittest
import os
from pathlib import Path
from compiler.lexer import Lexer
from compiler.tokens import TokenType
from compiler.preprocessor import Preprocessor
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.backends.codegen_c import CCodeGen

REPO_ROOT = Path(__file__).resolve().parent.parent
VEGA_SDK_PRESENT = (REPO_ROOT / "vega-sdk-gpx" / "include").exists()

@unittest.skipUnless(VEGA_SDK_PRESENT, "VEGA SDK is on the RISCV branch")
class TestVegaRiscvSDK(unittest.TestCase):
    def setUp(self):
        self.repo_root = REPO_ROOT
        self.sdk_gpx_inc = self.repo_root / "vega-sdk-gpx" / "include"

    def test_hex_and_bin_literals(self):
        """Verify lexer parses hex and binary integer literals."""
        source = "let a = 0x10004000; let b = 0b101010; let c = 0xFF;"
        tokens = Lexer(source).tokenize()
        int_tokens = [t for t in tokens if t.type == TokenType.INTEGER]
        self.assertEqual(len(int_tokens), 3)
        self.assertEqual(int_tokens[0].value, 0x10004000)
        self.assertEqual(int_tokens[1].value, 42)
        self.assertEqual(int_tokens[2].value, 255)

    def test_preprocessor_resolves_vega_headers(self):
        """Verify preprocessor resolves <vega/bsp.gpx> and peripheral headers."""
        p = Preprocessor(search_paths=[self.sdk_gpx_inc])
        src = '#include <vega/bsp.gpx>\nlet x = 10;'
        processed = p.process(src)
        self.assertIn("PIN_31", processed)
        self.assertIn("UART_0", processed)
        self.assertIn("TIMER_0", processed)

    def test_bare_metal_c_codegen(self):
        """Verify that bare-metal C generation produces proper guards and externs."""
        source = """
#include <vega/bsp.gpx>
#include <vega/led.gpx>
#include <vega/timer.gpx>

fn main() -> int {
    on_LED(PIN_31);
    udelay(1000);
    off_LED(PIN_31);
    return 0;
}
"""
        p = Preprocessor(search_paths=[self.sdk_gpx_inc])
        processed = p.process(source)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir_mod)

        self.assertIn("__riscv", c_code)
        self.assertIn("BARE_METAL", c_code)
        self.assertIn("on_LED", c_code)
        self.assertIn("off_LED", c_code)
        self.assertIn("udelay", c_code)

    def test_riscv_simulator_and_register_map(self):
        """Verify RISC-V architectural register simulator and hardware state tracking."""
        from compiler.riscv_sim import RISCVSimulator
        sim = RISCVSimulator()

        # x0 is hardwired to 0
        sim.set_reg(0, 12345)
        self.assertEqual(sim.get_reg(0), 0)

        # General registers and 32-bit masking
        sim.set_reg(10, 0x1FFFFFFFF)  # a0
        self.assertEqual(sim.get_reg(10), 0xFFFFFFFF)

        # Peripheral simulation hooks
        sim.hook_on_led(31)
        self.assertEqual(sim.gpio_pins[31], 1)
        sim.hook_off_led(31)
        self.assertEqual(sim.gpio_pins[31], 0)

        sim.hook_gpio_write(5, 1)
        self.assertEqual(sim.hook_gpio_read(5), 1)

        sim.hook_udelay(500)
        self.assertGreater(sim.mcycle, 0)

        sim.hook_pwmc_init(0, 400, 200)
        self.assertEqual(sim.pwm_channels[0]["period"], 400)
        self.assertEqual(sim.pwm_channels[0]["duty"], 200)
        self.assertTrue(sim.pwm_channels[0]["enabled"])

        # Register map dump should execute cleanly without encoding errors
        import io, sys
        captured = io.StringIO()
        old_stdout = sys.stdout
        try:
            sys.stdout = captured
            sim.dump_register_map()
        finally:
            sys.stdout = old_stdout

        out = captured.getvalue()
        self.assertIn("RISC-V 32-BIT ARCHITECTURAL REGISTER MAP", out)
        self.assertIn("x10", out)
        self.assertIn("PWMC Controller", out)

    def test_vm_execution_with_riscv_sim(self):
        """Verify IRVirtualMachine executes VEGA HAL code with RISC-V hardware simulation enabled."""
        from compiler.ir_vm import IRVirtualMachine
        source = """
#include <vega/bsp.gpx>
#include <vega/led.gpx>
#include <vega/timer.gpx>

fn main() -> int {
    let pin = PIN_31;
    on_LED(pin);
    udelay(100);
    off_LED(pin);
    return 42;
}
"""
        p = Preprocessor(search_paths=[self.sdk_gpx_inc])
        processed = p.process(source)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)

        vm = IRVirtualMachine(ir_mod, enable_riscv_sim=True)
        ret = vm.run("main")
        self.assertEqual(ret, 42)
        self.assertIsNotNone(vm.riscv_sim)
        self.assertEqual(vm.riscv_sim.get_reg(10), 42)  # a0 holds return value
        self.assertGreater(vm.riscv_sim.minstret, 0)
        self.assertGreater(vm.riscv_sim.mcycle, 0)

    def test_detect_riscv_toolchain_and_compile(self):
        """Verify toolchain detection and bare-metal compilation pipeline."""
        toolchain = CCodeGen.detect_riscv_toolchain()
        self.assertIsNotNone(toolchain["gcc"])
        self.assertIsNotNone(toolchain["objcopy"])
        self.assertIsNotNone(toolchain["sdk"])

        import tempfile
        source = """
#include <vega/bsp.gpx>
#include <vega/led.gpx>

fn main() -> int {
    on_LED(PIN_31);
    off_LED(PIN_31);
    return 0;
}
"""
        p = Preprocessor(search_paths=[self.sdk_gpx_inc])
        processed = p.process(source)
        ast = Parser(Lexer(processed).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        c_code = CCodeGen().generate(ir_mod)

        with tempfile.NamedTemporaryFile(suffix=".c", delete=False) as tmp_c:
            tmp_c.write(c_code.encode("utf-8"))
            tmp_c_path = Path(tmp_c.name)

        out_bin = tmp_c_path.with_suffix(".bin")
        try:
            res = CCodeGen.compile_riscv_baremetal(tmp_c_path, out_bin, include_dirs=[self.sdk_gpx_inc])
            self.assertEqual(res.returncode, 0)
            self.assertTrue(out_bin.exists())
            self.assertGreater(out_bin.stat().st_size, 0)
        finally:
            if tmp_c_path.exists():
                tmp_c_path.unlink()
            if out_bin.exists():
                out_bin.unlink()
            elf = out_bin.with_suffix(".elf")
            if elf.exists():
                elf.unlink()

    def test_preflash_memory_analyzer(self):
        """Verify Pre-Flash Memory Layout Analyzer produces sections, gauges, and hazard reports."""
        from compiler.memory_analyzer import MemoryAnalyzer
        source = """
#include <vega/bsp.gpx>
#include <vega/led.gpx>

fn main() -> int {
    let pin = PIN_31;
    on_LED(pin);
    off_LED(pin);
    return 0;
}
"""
        p = Preprocessor(search_paths=[self.sdk_gpx_inc])
        processed = p.process(source)
        ast = Parser(Lexer(processed).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)

        report = MemoryAnalyzer.analyze(ir_mod)
        self.assertGreater(report.flash_used, 0)
        self.assertGreater(report.ram_used, 0)
        self.assertGreater(report.stack_headroom, 0)
        self.assertGreaterEqual(len(report.sections), 5)
        self.assertEqual(len(report.hazards), 0)

        # Ensure printing report works without encoding or formatting errors
        import io, sys
        captured = io.StringIO()
        old_stdout = sys.stdout
        try:
            sys.stdout = captured
            report.print_report()
        finally:
            sys.stdout = old_stdout

        out = captured.getvalue()
        self.assertIn("PRE-FLASH MEMORY LAYOUT & SILICON BUDGET DEBUGGER", out)
        self.assertIn("Flash (ROM) Budget", out)
        self.assertIn("SRAM (RAM) Budget", out)
        self.assertIn(".text", out)
        self.assertIn(".stack", out)
        self.assertIn("PERIPHERAL MEMORY-MAPPED I/O", out)




if __name__ == "__main__":
    unittest.main()
