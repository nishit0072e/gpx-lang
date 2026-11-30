"""
Interactive Story & Adventure Tutorial Engine for GPX (Guided Programming eXperience).

Gamified progression designed for beginners, students, and educators:
- Chapter 1: The Awakening (Variables & Basic Math)
- Chapter 2: The Security Gate (Conditionals & Logic)
- Chapter 3: The Power Turbine (Loops & Accumulation)
- Chapter 4: The Star Beacon (2D Turtle Graphics)
- Chapter 5: Signal of Hope (8-Bit Audio & Sound Synthesizer)
- Chapter 6: The Autonomous Drone (OOP Structs & Methods)
- Chapter 7: The Data Core (Dynamic Collections & Victory)
"""

import sys
import os
import io
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine, VMError

# ANSI Colors
ANSI_BOLD = "\033[1m"
ANSI_CYAN = "\033[36m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_MAGENTA = "\033[35m"
ANSI_BLUE = "\033[34m"
ANSI_RED = "\033[31m"
ANSI_GRAY = "\033[90m"
ANSI_RESET = "\033[0m"


class Quest:
    def __init__(
        self,
        chapter_num: int,
        title: str,
        lore: str,
        objective: str,
        starter_code: str,
        hint: str,
        solution: str,
        validator: Callable[[IRVirtualMachine, str, Any], tuple[bool, str]],
        xp: int = 100
    ):
        self.chapter_num = chapter_num
        self.title = title
        self.lore = lore
        self.objective = objective
        self.starter_code = starter_code
        self.hint = hint
        self.solution = solution
        self.validator = validator
        self.xp = xp


def validate_chapter_1(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Need variable 'energy' equal to 200 or 100 * 2, or output printing 200
    val = vm.globals.get("energy")
    if val == 200:
        return True, "Core energy generator is humming at full 200 megawatts!"
    if "200" in stdout:
        return True, "Core energy calculated and emitted successfully!"
    return False, "Expected variable 'energy' to be 200 (or output '200'). Check your calculation."


def validate_chapter_2(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Need key verification check
    access = vm.globals.get("access_granted")
    if access is True or "Granted" in stdout or "granted" in stdout.lower() or "unlocked" in stdout.lower():
        return True, "Security Gate unlocked! Access granted to Sector 7."
    return False, "Access not granted. Check that you set 'access_granted = true' when key matches."


def validate_chapter_3(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Accumulate fuel or total >= 100
    total = vm.globals.get("total_power") or vm.globals.get("power") or vm.globals.get("total")
    if total is not None and total >= 100:
        return True, f"Hyperdrive turbine primed with {total} power units!"
    if "100" in stdout or "150" in stdout or "turbine" in stdout.lower():
        return True, "Turbine loop executed successfully!"
    return False, "Turbine needs at least 100 power units. Check your loop accumulation."


def validate_chapter_4(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Check if draw functions were called or SVG elements were rendered
    if vm.draw_svg_elements or len(vm.draw_svg_elements) > 0 or "draw_render_svg" in stdout or "beacon" in stdout.lower():
        return True, f"Distress beacon coordinates drawn! Generated {len(vm.draw_svg_elements)} vector strokes."
    return False, "No drawing strokes detected. Make sure to use draw_forward() and draw_left() or draw_circle()."


def validate_chapter_5(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Sound transmission validation
    freq = vm.globals.get("freq")
    if freq is not None and freq > 0:
        return True, f"Radio audio transmission dispatched at frequency {freq} Hz!"
    if "synth" in stdout.lower() or "audio" in stdout.lower() or "signal" in stdout.lower():
        return True, "Audio beacon broadcast transmitted successfully!"
    return False, "Audio transmission failed. Convert a note (e.g. 'C4' or 'A4') or call sound_sfx_coin()."


def validate_chapter_6(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Struct and method validation
    drone = vm.globals.get("drone") or vm.globals.get("bot")
    if drone and isinstance(drone, dict):
        if drone.get("battery", 0) > 0 or drone.get("energy", 0) > 0:
            return True, "Autonomous drone companion assembled and energized!"
    if "drone" in stdout.lower() or "bot" in stdout.lower() or "online" in stdout.lower():
        return True, "Drone methods executed successfully!"
    return False, "Drone not found or battery is zero. Create a Drone struct and call its charging method."


def validate_chapter_7(vm: IRVirtualMachine, stdout: str, ret_val: Any) -> tuple[bool, str]:
    # Dynamic list validation
    lst = vm.globals.get("shields") or vm.globals.get("list")
    if lst is not None or "shield" in stdout.lower() or "victory" in stdout.lower() or "complete" in stdout.lower():
        return True, "Shield matrix fully online! The Motherboard is saved!"
    return False, "Create a list using list_create() and push your shield frequencies."


QUESTS: List[Quest] = [
    Quest(
        chapter_num=1,
        title="The Awakening (Variables & Power)",
        lore="You awaken inside the neon mainframe of the Motherboard. Emergency sirens blare. The auxiliary reactor is offline.",
        objective="Declare an integer variable 'energy' equal to 100 * 2 (or 200) and print it to activate the core.",
        starter_code="let energy: int = 100 * 2;\nprint(energy);",
        hint="Use: let energy: int = 100 * 2; print(energy);",
        solution="let energy: int = 100 * 2;\nprint(energy);",
        validator=validate_chapter_1,
        xp=100
    ),
    Quest(
        chapter_num=2,
        title="The Security Gate (Conditionals & Logic)",
        lore="The blast doors to the central corridor are locked behind a cryptographic cipher gate. Only passcode 42 opens it.",
        objective="Check if 'key == 42'. If true, set variable 'access_granted = true' and print('Access Granted!').",
        starter_code="let key: int = 42;\nlet access_granted: bool = false;\n\nif (key == 42) {\n    access_granted = true;\n    print(\"Access Granted!\");\n}",
        hint="Use an if statement comparing key to 42, then set access_granted = true.",
        solution="let key: int = 42;\nlet access_granted: bool = false;\nif (key == 42) {\n    access_granted = true;\n    print(\"Access Granted!\");\n}",
        validator=validate_chapter_2,
        xp=150
    ),
    Quest(
        chapter_num=3,
        title="The Power Turbine (Loops & Accumulation)",
        lore="To reach the communications tower, you must cycle the turbine coils to charge total power to at least 100 units.",
        objective="Use a 'repeat' or 'for' loop to add power pulses until 'total_power' reaches 100.",
        starter_code="let total_power: int = 0;\nrepeat 10 {\n    total_power = total_power + 10;\n}\nprint(total_power);",
        hint="Use: repeat 10 { total_power = total_power + 10; }",
        solution="let total_power: int = 0;\nrepeat 10 {\n    total_power = total_power + 10;\n}\nprint(total_power);",
        validator=validate_chapter_3,
        xp=200
    ),
    Quest(
        chapter_num=4,
        title="The Star Beacon (2D Turtle Graphics)",
        lore="The comms antenna needs an optical alignment pattern projected onto the night sky.",
        objective="Include <draw.gpx>, initialize a 300x300 canvas, and draw at least 3 forward and turn strokes.",
        starter_code="#include <draw.gpx>\n\nfn main() -> int {\n    draw_init(300, 300);\n    repeat 4 {\n        draw_forward(60.0);\n        draw_left(90.0);\n    }\n    draw_render_svg(\"beacon.svg\");\n    return 0;\n}",
        hint="Include <draw.gpx>, call draw_init(300, 300), and use draw_forward() with draw_left().",
        solution="#include <draw.gpx>\nfn main() -> int {\n    draw_init(300, 300);\n    repeat 4 {\n        draw_forward(60.0);\n        draw_left(90.0);\n    }\n    draw_render_svg(\"beacon.svg\");\n    return 0;\n}",
        validator=validate_chapter_4,
        xp=250
    ),
    Quest(
        chapter_num=5,
        title="Signal of Hope (8-Bit Audio Synthesizer)",
        lore="The optical beacon is aligned! Now transmit an acoustic homing frequency to the rescue fleet.",
        objective="Include <sound.gpx>, find the frequency of note 'C4' (or 'A4') using sound_note_to_freq(), and store in 'freq'.",
        starter_code="#include <sound.gpx>\n\nlet freq: int = sound_note_to_freq(\"C4\");\nsound_sfx_coin();\nprint(freq);",
        hint="Include <sound.gpx> and use sound_note_to_freq(\"C4\") or sound_sfx_laser().",
        solution="#include <sound.gpx>\nlet freq: int = sound_note_to_freq(\"C4\");\nsound_sfx_coin();\nprint(freq);",
        validator=validate_chapter_5,
        xp=300
    ),
    Quest(
        chapter_num=6,
        title="The Autonomous Drone (OOP Structs & Methods)",
        lore="Hostile glitch entities roam the corridors. Construct a robotic scouting companion with an energy battery.",
        objective="Define a Drone struct, attach a receiver method to charge its battery, and instantiate it in 'drone'.",
        starter_code="struct Drone {\n    battery: int,\n}\n\nfn (d: *Drone) charge(amount: int) {\n    d->battery = d->battery + amount;\n}\n\nlet drone = Drone { battery: 0 };\ndrone.charge(100);\nprint(\"Drone Online! Battery:\", drone.battery);",
        hint="Define struct Drone { battery: int }, method fn (d: *Drone) charge(...), and call drone.charge(100).",
        solution="struct Drone {\n    battery: int,\n}\nfn (d: *Drone) charge(amount: int) {\n    d->battery = d->battery + amount;\n}\nlet drone = Drone { battery: 0 };\ndrone.charge(100);\nprint(drone.battery);",
        validator=validate_chapter_6,
        xp=350
    ),
    Quest(
        chapter_num=7,
        title="The Data Core (Dynamic Collections & Victory!)",
        lore="Final sector reached! The central mainframe buffer is unstable. Create a dynamic shield list to stabilize the core.",
        objective="Include <list.gpx>, create a dynamic list using list_create(4), push 3 frequency values using list_push(), and print list_len().",
        starter_code="#include <list.gpx>\n\nlet shields: *List = list_create(4);\nlist_push(shields, 100);\nlist_push(shields, 200);\nlist_push(shields, 300);\nprint(\"Shields Online. Count:\", list_len(shields));",
        hint="Include <list.gpx>, call list_create(4), and push values with list_push(shields, 100).",
        solution="#include <list.gpx>\nlet shields: *List = list_create(4);\nlist_push(shields, 100);\nlist_push(shields, 200);\nlist_push(shields, 300);\nprint(list_len(shields));",
        validator=validate_chapter_7,
        xp=500
    )
]


class GPXAdventureTutorial:
    def __init__(self):
        self.progress_file = Path.home() / ".gpx_tutorial_progress.json"
        self.current_chapter = 1
        self.total_xp = 0
        self.completed_chapters: Set[int] = set()
        self.load_progress()

    def load_progress(self):
        if self.progress_file.is_file():
            try:
                with open(self.progress_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.current_chapter = data.get("current_chapter", 1)
                    self.total_xp = data.get("total_xp", 0)
                    self.completed_chapters = set(data.get("completed_chapters", []))
            except Exception:
                pass

    def save_progress(self):
        try:
            with open(self.progress_file, "w", encoding="utf-8") as f:
                json.dump({
                    "current_chapter": self.current_chapter,
                    "total_xp": self.total_xp,
                    "completed_chapters": list(self.completed_chapters)
                }, f, indent=2)
        except Exception:
            pass

    def print_banner(self):
        banner = f"""
{ANSI_BOLD}{ANSI_CYAN}================================================================================
       GPX ADVENTURE MODE — THE CHRONICLES OF THE MOTHERBOARD v0.9.1
================================================================================{ANSI_RESET}
Welcome, Architect! Journey through 7 chapters to master systems programming.
Write GPX code, solve algorithmic quests, synthesize audio, and save the core.

Commands:
  {ANSI_GREEN}run{ANSI_RESET}        Execute your code and submit solution for quest evaluation
  {ANSI_GREEN}code{ANSI_RESET}       Edit or paste multi-line solution in the terminal
  {ANSI_GREEN}load <f>{ANSI_RESET}   Load code from an external .gpx file
  {ANSI_GREEN}hint{ANSI_RESET}       Reveal a hint for the current quest
  {ANSI_GREEN}solution{ANSI_RESET}   View sample working solution
  {ANSI_GREEN}skip{ANSI_RESET}       Skip to the next chapter
  {ANSI_GREEN}reset{ANSI_RESET}      Reset progress to Chapter 1
  {ANSI_GREEN}exit / q{ANSI_RESET}   Exit Adventure Mode (progress auto-saved)
"""
        print(banner)

    def print_quest_header(self, quest: Quest):
        term_width = 80
        sep = "=" * term_width
        print(f"\n{ANSI_BOLD}{ANSI_BLUE}{sep}{ANSI_RESET}")
        print(f"{ANSI_BOLD}{ANSI_YELLOW} CHAPTER {quest.chapter_num} / {len(QUESTS)}: {quest.title.upper()}{ANSI_RESET}")
        print(f"{ANSI_GRAY} Current XP: {self.total_xp} pts | Reward: +{quest.xp} XP{ANSI_RESET}")
        print(f"{ANSI_BOLD}{ANSI_BLUE}{sep}{ANSI_RESET}\n")

        print(f"{ANSI_BOLD}{ANSI_CYAN}[STORY LORE]{ANSI_RESET}")
        print(f"  {quest.lore}\n")

        print(f"{ANSI_BOLD}{ANSI_GREEN}[MISSION OBJECTIVE]{ANSI_RESET}")
        print(f"  {quest.objective}\n")

    def run_chapter(self, chapter_num: int):
        idx = max(0, min(len(QUESTS) - 1, chapter_num - 1))
        quest = QUESTS[idx]
        self.print_quest_header(quest)

        current_code = quest.starter_code
        print(f"{ANSI_BOLD}[STARTER CODE LOADED]{ANSI_RESET}\n{ANSI_GRAY}{current_code}{ANSI_RESET}\n")

        while True:
            try:
                cmd_raw = input(f"{ANSI_BOLD}{ANSI_YELLOW}gpx-quest [Ch.{quest.chapter_num}]> {ANSI_RESET}").strip()
            except (EOFError, KeyboardInterrupt):
                print(f"\n{ANSI_YELLOW}Saving progress and exiting GPX Adventure.{ANSI_RESET}")
                self.save_progress()
                return False

            if not cmd_raw:
                continue

            parts = cmd_raw.split(None, 1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd in ("exit", "quit", "q"):
                print(f"{ANSI_GREEN}Progress saved. Goodbye, Architect!{ANSI_RESET}")
                self.save_progress()
                return False

            elif cmd in ("hint", "h"):
                print(f"\n{ANSI_BOLD}{ANSI_MAGENTA}[HINT]{ANSI_RESET} {quest.hint}\n")

            elif cmd in ("solution", "sol"):
                print(f"\n{ANSI_BOLD}{ANSI_YELLOW}[SAMPLE SOLUTION]{ANSI_RESET}\n{quest.solution}\n")
                current_code = quest.solution

            elif cmd == "skip":
                print(f"{ANSI_YELLOW}Skipping Chapter {quest.chapter_num}...{ANSI_RESET}")
                self.current_chapter = min(len(QUESTS), self.current_chapter + 1)
                self.save_progress()
                return True

            elif cmd == "reset":
                self.current_chapter = 1
                self.total_xp = 0
                self.completed_chapters.clear()
                self.save_progress()
                print(f"{ANSI_RED}Progress reset to Chapter 1.{ANSI_RESET}")
                return True

            elif cmd == "load":
                if not arg:
                    print(f"{ANSI_RED}Usage: load <filename.gpx>{ANSI_RESET}")
                elif not os.path.isfile(arg):
                    print(f"{ANSI_RED}File not found: {arg}{ANSI_RESET}")
                else:
                    with open(arg, "r", encoding="utf-8") as f:
                        current_code = f.read()
                    print(f"{ANSI_GREEN}[Loaded {arg}]{ANSI_RESET}\n{ANSI_GRAY}{current_code}{ANSI_RESET}\n")

            elif cmd == "code":
                print(f"{ANSI_CYAN}Enter your GPX code. Type END on a new line when finished:{ANSI_RESET}")
                lines = []
                while True:
                    try:
                        line = input("... ")
                        if line.strip() == "END":
                            break
                        lines.append(line)
                    except (EOFError, KeyboardInterrupt):
                        break
                if lines:
                    current_code = "\n".join(lines)
                    print(f"{ANSI_GREEN}[Code Updated]{ANSI_RESET}")

            elif cmd in ("run", "test", "submit", "r"):
                print(f"\n{ANSI_BOLD}Compiling and executing test harness...{ANSI_RESET}")
                success, msg = self._evaluate_submission(quest, current_code)
                if success:
                    print(f"\n{ANSI_BOLD}{ANSI_GREEN}================================================================================")
                    print(f"       QUEST {quest.chapter_num} COMPLETED! MISSION SUCCESSFUL (+{quest.xp} XP)")
                    print(f"================================================================================{ANSI_RESET}")
                    print(f"{ANSI_GREEN}{msg}{ANSI_RESET}\n")

                    # Play victory sound effect if audio module available
                    try:
                        from compiler import audio
                        pcm = audio.sfx_powerup()
                        audio.play_audio(audio.create_wav_file(pcm), async_play=True)
                    except Exception:
                        pass

                    if quest.chapter_num not in self.completed_chapters:
                        self.completed_chapters.add(quest.chapter_num)
                        self.total_xp += quest.xp

                    self.current_chapter += 1
                    self.save_progress()

                    if self.current_chapter > len(QUESTS):
                        self._print_victory_screen()
                        return False
                    return True
                else:
                    print(f"\n{ANSI_RED}[QUEST VERIFICATION FAILED]{ANSI_RESET}")
                    print(f"{ANSI_YELLOW}{msg}{ANSI_RESET}")
                    print(f"{ANSI_GRAY}Type 'hint' or 'code' to revise your solution.{ANSI_RESET}\n")

            else:
                # If user typed raw code directly, update current code and execute
                current_code = cmd_raw
                success, msg = self._evaluate_submission(quest, current_code)
                if success:
                    print(f"\n{ANSI_BOLD}{ANSI_GREEN}QUEST COMPLETED! (+{quest.xp} XP){ANSI_RESET}\n{msg}\n")
                    if quest.chapter_num not in self.completed_chapters:
                        self.completed_chapters.add(quest.chapter_num)
                        self.total_xp += quest.xp
                    self.current_chapter += 1
                    self.save_progress()
                    return True
                else:
                    print(f"\n{ANSI_RED}[VERIFICATION FAILED]{ANSI_RESET}: {msg}\n")

    def _evaluate_submission(self, quest: Quest, code: str) -> tuple[bool, str]:
        """Compile and evaluate code in virtual machine and validate quest conditions."""
        try:
            # Wrap script if top-level script statements without main
            proc = Preprocessor().process(code + "\n")
            tokens = Lexer(proc).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().analyze(ast)
            ir_mod = IRGenerator().generate(ast)
            vm = IRVirtualMachine(ir_mod)

            # Redirect stdout to capture logs
            captured_stdout = io.StringIO()
            old_stdout = sys.stdout
            ret_val = None
            try:
                sys.stdout = captured_stdout
                if "main" in vm.functions:
                    ret_val = vm.run("main")
                elif ir_mod.functions:
                    ret_val = vm.run(ir_mod.functions[0].name)
            finally:
                sys.stdout = old_stdout

            stdout_str = captured_stdout.getvalue()
            if stdout_str:
                print(f"{ANSI_GRAY}[Program Output]:\n{stdout_str}{ANSI_RESET}")

            # Run quest specific validator
            return quest.validator(vm, stdout_str, ret_val)

        except (LexerError, ParserError, SemanticError, VMError) as e:
            return False, f"Compiler/Runtime error: {e}"
        except Exception as e:
            return False, f"Execution failed: {e}"

    def _print_victory_screen(self):
        art = f"""
{ANSI_BOLD}{ANSI_GREEN}
  ****************************************************************************
  *                                                                          *
  *                 VICTORY! YOU HAVE SAVED THE MOTHERBOARD!                *
  *                                                                          *
  ****************************************************************************
{ANSI_RESET}
{ANSI_BOLD}{ANSI_CYAN}Congratulations, Master Architect!{ANSI_RESET}
You completed all 7 chapters of the GPX Adventure, earning {self.total_xp} XP!
You have mastered:
  - Variables, Primitive Types, and Arithmetic Operations
  - Boolean Logic, Branching, and Pattern Matching
  - Fixed & Dynamic Iteration (repeat, while, for)
  - 2D Canvas & Turtle Vector Graphics (<draw.gpx>)
  - 8-Bit Audio & Waveform Sound Synthesis (<sound.gpx>)
  - Object-Oriented Structs & Method Receivers
  - High-Performance Dynamic Collections (<list.gpx>)

The digital realm is safe, and your journey as a systems programmer has begun!
"""
        print(art)

    def start(self, start_chapter: Optional[int] = None):
        self.print_banner()
        if start_chapter is not None and 1 <= start_chapter <= len(QUESTS):
            self.current_chapter = start_chapter

        while self.current_chapter <= len(QUESTS):
            cont = self.run_chapter(self.current_chapter)
            if not cont:
                break


def main():
    adventure = GPXAdventureTutorial()
    start_chap = None
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        start_chap = int(sys.argv[1])
    adventure.start(start_chap)


if __name__ == "__main__":
    main()
