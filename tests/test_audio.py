import unittest
import os
import sys
import subprocess
import tempfile
from pathlib import Path

from compiler.audio import (
    note_to_freq, generate_pcm, create_wav_header, create_wav_file, export_wav,
    SOUND_WAVE_SQUARE, SOUND_WAVE_SINE, SOUND_WAVE_TRIANGLE, SOUND_WAVE_SAWTOOTH, SOUND_WAVE_NOISE,
    sfx_laser, sfx_jump, sfx_coin, sfx_explosion, sfx_powerup, sfx_gameover
)
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.optimizer import IROptimizer
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.preprocessor import Preprocessor


class TestAudioSynthesizer(unittest.TestCase):
    def test_note_to_frequency_calculations(self):
        self.assertEqual(note_to_freq("A4"), 440)
        self.assertEqual(note_to_freq("A3"), 220)
        self.assertEqual(note_to_freq("A5"), 880)
        self.assertEqual(note_to_freq("C4"), 262)
        self.assertEqual(note_to_freq("C5"), 523)
        self.assertEqual(note_to_freq("REST"), 0)
        self.assertEqual(note_to_freq(""), 0)

    def test_pcm_waveform_generation(self):
        # 100ms at 22050Hz = 2205 samples = 4410 bytes
        dur = 100
        expected_bytes = int((22050 * dur) / 1000) * 2

        pcm_sq = generate_pcm(SOUND_WAVE_SQUARE, 440, 440, dur)
        self.assertEqual(len(pcm_sq), expected_bytes)

        pcm_sin = generate_pcm(SOUND_WAVE_SINE, 440, 440, dur)
        self.assertEqual(len(pcm_sin), expected_bytes)

        pcm_tri = generate_pcm(SOUND_WAVE_TRIANGLE, 440, 440, dur)
        self.assertEqual(len(pcm_tri), expected_bytes)

        pcm_saw = generate_pcm(SOUND_WAVE_SAWTOOTH, 440, 440, dur)
        self.assertEqual(len(pcm_saw), expected_bytes)

        pcm_noise = generate_pcm(SOUND_WAVE_NOISE, 440, 440, dur)
        self.assertEqual(len(pcm_noise), expected_bytes)

    def test_wav_file_structure(self):
        pcm = generate_pcm(SOUND_WAVE_SINE, 440, 440, 50)
        wav_bytes = create_wav_file(pcm)
        self.assertEqual(len(wav_bytes), 44 + len(pcm))
        self.assertEqual(wav_bytes[:4], b"RIFF")
        self.assertEqual(wav_bytes[8:12], b"WAVE")
        self.assertEqual(wav_bytes[12:16], b"fmt ")
        self.assertEqual(wav_bytes[36:40], b"data")

    def test_sfx_presets_generation(self):
        self.assertGreater(len(sfx_laser()), 1000)
        self.assertGreater(len(sfx_jump()), 1000)
        self.assertGreater(len(sfx_coin()), 1000)
        self.assertGreater(len(sfx_explosion()), 1000)
        self.assertGreater(len(sfx_powerup()), 1000)
        self.assertGreater(len(sfx_gameover()), 1000)

    def test_vm_sound_builtins_execution(self):
        code = """
        #include <sound.gpx>

        fn main() -> int {
            let f: int = sound_note_to_freq("A4");
            let c: int = sound_note_to_freq("C4");
            print(f);
            print(c);
            let s1: int = sound_sfx_laser();
            let s2: int = sound_sfx_coin();
            print(s1);
            print(s2);
            return 0;
        }
        """
        prep = Preprocessor()
        expanded = prep.process(code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        opt_mod = IROptimizer().optimize(ir_mod)
        vm = IRVirtualMachine(opt_mod)
        vm.run()

        self.assertIn("440", vm.output_log)
        self.assertIn("262", vm.output_log)
        # sound_sfx_* returns 1 when OS audio playback succeeds, 0 on headless CI runners without audio hardware
        self.assertEqual(len(vm.output_log), 4)
        self.assertIn(vm.output_log[2], ("0", "1"))
        self.assertIn(vm.output_log[3], ("0", "1"))

    def test_wav_file_export_in_vm(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            wav_path = str(Path(tmp_dir) / "test_out.wav").replace("\\", "/")
            code = f"""
            #include <sound.gpx>

            fn main() -> int {{
                let res: int = sound_export_wav("{wav_path}", SOUND_WAVE_SQUARE, 440, 200);
                print(res);
                return 0;
            }}
            """
            prep = Preprocessor()
            expanded = prep.process(code)
            tokens = Lexer(expanded).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().analyze(ast)
            ir_mod = IRGenerator().generate(ast)
            opt_mod = IROptimizer().optimize(ir_mod)
            vm = IRVirtualMachine(opt_mod)
            vm.run()

            self.assertIn("1", vm.output_log)
            p = Path(wav_path)
            self.assertTrue(p.is_file())
            self.assertGreater(p.stat().st_size, 1000)

    def test_native_c_sound_compilation(self):
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No C compiler available")

        with tempfile.TemporaryDirectory() as tmp_dir:
            wav_path = str(Path(tmp_dir) / "native_sound.wav").replace("\\", "/")
            code = f"""
            #include <sound.gpx>

            fn main() -> int {{
                let f: int = sound_note_to_freq("A4");
                printf("Freq: %lld\\n", f);
                let ok: int = sound_export_wav("{wav_path}", SOUND_WAVE_SQUARE, 440, 150);
                printf("WAV Export: %lld\\n", ok);
                return 0;
            }}
            """
            prep = Preprocessor()
            expanded = prep.process(code)
            tokens = Lexer(expanded).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().analyze(ast)
            ir_mod = IRGenerator().generate(ast)
            opt_mod = IROptimizer().optimize(ir_mod)
            c_code = CCodeGen().generate(opt_mod)

            c_file = Path(tmp_dir) / "prog.c"
            c_file.write_text(c_code, encoding="utf-8")
            bin_ext = ".exe" if sys.platform == "win32" else ""
            out_bin = Path(tmp_dir) / f"prog{bin_ext}"
            res = CCodeGen.compile_to_binary(c_file, out_bin)
            self.assertEqual(res.returncode, 0, f"Compilation failed: {res.stderr}\nCode:\n{c_code}")
            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=10)
            self.assertEqual(run_res.returncode, 0, f"Execution failed: {run_res.stderr}")
            self.assertIn("Freq: 440", run_res.stdout)
            self.assertIn("WAV Export: 1", run_res.stdout)
            self.assertTrue(Path(wav_path).is_file())


if __name__ == "__main__":
    unittest.main()
