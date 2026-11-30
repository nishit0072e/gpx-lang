"""
Interactive GPX Read-Eval-Print Loop (REPL).
Provides immediate code evaluation, persistent state, live variable tracking,
audio playback, turtle canvas integration, and real-time step debugging.
"""

import sys
import os
from typing import Dict, Any, List, Optional
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator, IRModule
from compiler.optimizer import IROptimizer
from compiler.ir_vm import IRVirtualMachine, VMError, Pointer, HeapPointer
from compiler.preprocessor import Preprocessor
from compiler.debugger import GPXDebugger


ANSI_BOLD = "\033[1m"
ANSI_CYAN = "\033[36m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_MAGENTA = "\033[35m"
ANSI_BLUE = "\033[34m"
ANSI_RED = "\033[31m"
ANSI_GRAY = "\033[90m"
ANSI_RESET = "\033[0m"


class GPXRepl:
    """
    GPX Interactive Read-Eval-Print Loop session.
    Maintains persistent declarations (functions, structs, variables) across lines.
    """
    def __init__(self):
        self.preprocessor = Preprocessor()
        self.accumulated_includes = ""
        self.accumulated_declarations = ""
        self.accumulated_source_prefix = ""
        self.session_vars: Dict[str, Any] = {}
        self.last_ir: Optional[str] = None
        self.last_ast: Optional[Any] = None
        self.history_lines: List[str] = []

        # Persistent VM instance
        dummy_mod = IRModule()
        self.vm = IRVirtualMachine(dummy_mod)

    def print_banner(self):
        banner = f"""
{ANSI_BOLD}{ANSI_CYAN}================================================================================
          GPX Interactive Shell v0.9.1 (Guided Programming eXperience)
================================================================================{ANSI_RESET}
Welcome! Type GPX expressions, declarations, or DSA & sound statements.
Type {ANSI_BOLD}.help{ANSI_RESET} for commands, {ANSI_BOLD}.vars{ANSI_RESET} to view variables, {ANSI_BOLD}.step <expr>{ANSI_RESET} to debug, {ANSI_BOLD}.exit{ANSI_RESET} to quit.
"""
        print(banner)

    def print_help(self):
        help_text = f"""
{ANSI_BOLD}GPX REPL Commands:{ANSI_RESET}
  {ANSI_GREEN}.help{ANSI_RESET}               Show this commands guide
  {ANSI_GREEN}.vars{ANSI_RESET}               List all active variables, types, and values
  {ANSI_GREEN}.funcs{ANSI_RESET}              List defined functions in current session
  {ANSI_GREEN}.structs{ANSI_RESET}            List defined struct types
  {ANSI_GREEN}.mem, .heap{ANSI_RESET}         Inspect heap allocations and pointer states
  {ANSI_GREEN}.step <expr>{ANSI_RESET}        Step into an expression with the Real-Time Memory Inspector
  {ANSI_GREEN}.ir{ANSI_RESET}                 Show Three-Address Code (TAC) IR for the last statement
  {ANSI_GREEN}.ast{ANSI_RESET}                Show Abstract Syntax Tree for the last statement
  {ANSI_GREEN}.load <file.gpx>{ANSI_RESET}   Load and execute a .gpx source file into the session
  {ANSI_GREEN}.clear{ANSI_RESET}              Clear the terminal screen
  {ANSI_GREEN}.reset{ANSI_RESET}              Reset session state to a clean slate
  {ANSI_GREEN}.exit, .quit{ANSI_RESET}        Exit the interactive shell

{ANSI_BOLD}Quick Examples:{ANSI_RESET}
  {ANSI_YELLOW}gpx>{ANSI_RESET} let x = 40 + 2;
  {ANSI_YELLOW}gpx>{ANSI_RESET} x * 10;
  {ANSI_YELLOW}gpx>{ANSI_RESET} #include <sound.gpx>
  {ANSI_YELLOW}gpx>{ANSI_RESET} sound_sfx_coin();
  {ANSI_YELLOW}gpx>{ANSI_RESET} #include <list.gpx>
  {ANSI_YELLOW}gpx>{ANSI_RESET} let l = list_create(); l.push(10); l.pop();
"""
        print(help_text)

    def run(self):
        """Main REPL loop."""
        self.print_banner()

        # Persistent history configuration via ~/.gpx_history
        history_file = os.path.expanduser("~/.gpx_history")
        readline_mod = None
        try:
            import readline
            readline_mod = readline
        except ImportError:
            try:
                import pyreadline3 as readline
                readline_mod = readline
            except ImportError:
                pass

        if readline_mod:
            try:
                if os.path.exists(history_file):
                    readline_mod.read_history_file(history_file)
            except Exception:
                pass

        def _save_history():
            if readline_mod:
                try:
                    readline_mod.set_history_length(1000)
                    readline_mod.write_history_file(history_file)
                except Exception:
                    pass

        import atexit
        atexit.register(_save_history)

        multiline_buffer: List[str] = []
        brace_depth = 0

        try:
            while True:
                try:
                    prompt = f"{ANSI_CYAN}...  {ANSI_RESET}" if multiline_buffer else f"{ANSI_BOLD}{ANSI_CYAN}gpx> {ANSI_RESET}"
                    line = input(prompt)
                except (EOFError, KeyboardInterrupt):
                    print(f"\n{ANSI_YELLOW}Exiting GPX REPL.{ANSI_RESET}")
                    break

                stripped = line.strip()

                # Handle REPL meta commands (only when not inside a multiline block)
                if not multiline_buffer and stripped.startswith("."):
                    cmd_parts = stripped.split(None, 1)
                    cmd = cmd_parts[0].lower()
                    arg = cmd_parts[1].strip() if len(cmd_parts) > 1 else ""

                    if cmd in (".exit", ".quit", ".q"):
                        print("Goodbye!")
                        break
                    elif cmd in (".help", ".h"):
                        self.print_help()
                    elif cmd in (".vars", ".v"):
                        self._show_vars()
                    elif cmd in (".funcs", ".f"):
                        self._show_funcs()
                    elif cmd in (".mem", ".heap"):
                        self._show_heap()
                    elif cmd == ".ir":
                        if self.last_ir:
                            print(f"\n{ANSI_BOLD}=== TAC IR OF LAST EVALUATION ==={ANSI_RESET}\n{self.last_ir}")
                        else:
                            print(f"{ANSI_GRAY}(no IR generated yet){ANSI_RESET}")
                    elif cmd == ".ast":
                        if self.last_ast:
                            from compiler.main import format_ast
                            print(f"\n{ANSI_BOLD}=== AST OF LAST EVALUATION ==={ANSI_RESET}\n{format_ast(self.last_ast)}")
                        else:
                            print(f"{ANSI_GRAY}(no AST generated yet){ANSI_RESET}")
                    elif cmd == ".clear":
                        os.system("cls" if sys.platform == "win32" else "clear")
                    elif cmd == ".reset":
                        self.accumulated_includes = ""
                        self.accumulated_declarations = ""
                        self.accumulated_source_prefix = ""
                        self.session_vars = {}
                        self.vm = IRVirtualMachine(IRModule())
                        self.last_ir = None
                        self.last_ast = None
                        print(f"{ANSI_GREEN}Session reset successfully.{ANSI_RESET}")
                    elif cmd == ".load":
                        if not arg:
                            print(f"{ANSI_RED}Usage: .load <file.gpx>{ANSI_RESET}")
                        else:
                            self._load_file(arg)
                    elif cmd == ".step":
                        if not arg:
                            print(f"{ANSI_RED}Usage: .step <expression or statement>{ANSI_RESET}")
                        else:
                            self._step_expression(arg)
                    else:
                        print(f"{ANSI_RED}Unknown command '{cmd}'. Type .help for available commands.{ANSI_RESET}")
                    continue

                if not stripped and not multiline_buffer:
                    continue

                # Track open/close braces for multiline input
                open_count = line.count("{")
                close_count = line.count("}")
                brace_depth += (open_count - close_count)

                multiline_buffer.append(line)

                if brace_depth > 0:
                    continue  # Continue reading inside open block

                # Full snippet ready to execute
                code = "\n".join(multiline_buffer)
                multiline_buffer = []
                brace_depth = 0

                self._eval_input(code)
        finally:
            _save_history()

    def _show_vars(self):
        print(f"\n{ANSI_BOLD}=== SESSION VARIABLES ==={ANSI_RESET}")
        vars_to_show = {k: v for k, v in self.vm.globals.items() if not k.startswith("t") or not k[1:].isdigit()}
        if not vars_to_show:
            print(f"  {ANSI_GRAY}(no variables currently defined){ANSI_RESET}")
            return
        for k, v in sorted(vars_to_show.items()):
            t_name = type(v).__name__
            v_str = f'"{v}"' if isinstance(v, str) else str(v)
            print(f"  {ANSI_BOLD}{k}{ANSI_RESET} = {ANSI_YELLOW}{v_str}{ANSI_RESET}  {ANSI_GRAY}[{t_name}]{ANSI_RESET}")

    def _show_funcs(self):
        print(f"\n{ANSI_BOLD}=== REGISTERED FUNCTIONS ==={ANSI_RESET}")
        user_funcs = [fn for fn in self.vm.functions.keys() if fn != "main" and not fn.startswith("gpx_anon_")]
        if not user_funcs:
            print(f"  {ANSI_GRAY}(no custom functions defined yet){ANSI_RESET}")
        else:
            for fn in sorted(user_funcs):
                func_obj = self.vm.functions[fn]
                params_str = ", ".join(func_obj.params)
                print(f"  {ANSI_CYAN}fn {fn}({params_str}){ANSI_RESET}")

    def _show_heap(self):
        print(f"\n{ANSI_BOLD}=== CURRENT HEAP ALLOCATIONS ==={ANSI_RESET}")
        if not self.vm.heap:
            print(f"  {ANSI_GRAY}(heap is empty — no active allocations){ANSI_RESET}")
            return
        for bid, b in self.vm.heap.items():
            status = f"{ANSI_RED}[FREED]{ANSI_RESET}" if b.freed else f"{ANSI_GREEN}[ACTIVE]{ANSI_RESET}"
            preview = b.data[:8]
            fields_str = f" | fields: {b.fields}" if b.fields else ""
            print(f"  Block #{bid:02d} ({b.size}B) {status} data: {preview}{fields_str}")

    def _load_file(self, path_str: str):
        from pathlib import Path
        p = Path(path_str)
        if not p.is_file():
            print(f"{ANSI_RED}File not found: {p}{ANSI_RESET}")
            return
        try:
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
            self._eval_input(content, is_load=True)
            print(f"{ANSI_GREEN}[OK] Loaded and evaluated {p.name}{ANSI_RESET}")
        except Exception as e:
            print(f"{ANSI_RED}[LOAD ERROR] {e}{ANSI_RESET}")

    def _step_expression(self, expr_str: str):
        """Launch the Real-Time Memory Inspector on a single expression."""
        if not expr_str.endswith(";"):
            expr_str += ";"
        wrapped = f"fn main() -> int {{\n    {expr_str}\n    return 0;\n}}"

        # Build variable restoration prelude from persistent VM globals
        prelude_lines = []
        for vname, val in self.vm.globals.items():
            if vname.startswith("t") and vname[1:].isdigit():
                continue
            if vname.startswith("__"):
                continue
            if isinstance(val, str):
                prelude_lines.append(f'let {vname}: string = "{val}";')
            elif isinstance(val, bool):
                prelude_lines.append(f'let {vname}: bool = {"true" if val else "false"};')
            elif isinstance(val, float):
                prelude_lines.append(f'let {vname}: double = {val};')
            elif isinstance(val, int):
                prelude_lines.append(f'let {vname}: int = {val};')
            elif val is None:
                prelude_lines.append(f'let {vname}: *int = null;')

        prelude_code = "\n".join(prelude_lines)

        auto_includes = []
        combined_src = self.accumulated_includes + "\n" + expr_str
        if any(fn in expr_str for fn in ("malloc", "free", "calloc", "realloc")) and "memory.gpx" not in combined_src:
            auto_includes.append("#include <memory.gpx>")
        if "sound_" in expr_str and "sound.gpx" not in combined_src:
            auto_includes.append("#include <sound.gpx>")
        if any(fn in expr_str for fn in ("fopen", "read_file", "write_file")) and "io.gpx" not in combined_src:
            auto_includes.append("#include <io.gpx>")

        auto_inc_str = "\n".join(auto_includes)
        full_raw = f"""
{auto_inc_str}
{self.accumulated_includes}
{prelude_code}
{self.accumulated_declarations}
{wrapped}
"""
        try:
            full_source = self.preprocessor.process(full_raw)
            tokens = Lexer(full_source).tokenize()
            ast = Parser(tokens).parse()
            SemanticAnalyzer().analyze(ast)
            ir_mod = IRGenerator().generate(ast)
            dbg = GPXDebugger(ir_mod, entry_point="main")
            dbg.run_interactive()
        except Exception as e:
            print(f"{ANSI_RED}[DEBUGGER ERROR] {e}{ANSI_RESET}")

    def _eval_input(self, code: str, is_load: bool = False):
        """Evaluate a code fragment in the REPL session."""
        stripped = code.strip()

        # Handle #include directives
        if stripped.startswith("#include") or stripped.startswith("include "):
            try:
                processed = self.preprocessor.process(stripped + "\n")
                self.accumulated_includes += "\n" + stripped
                self.accumulated_source_prefix += "\n" + stripped
                print(f"{ANSI_GREEN}[Included library]{ANSI_RESET}")
            except Exception as e:
                print(f"{ANSI_RED}[INCLUDE ERROR] {e}{ANSI_RESET}")
            return

        # Build variable restoration prelude from persistent VM globals
        prelude_lines = []
        for vname, val in self.vm.globals.items():
            if vname.startswith("t") and vname[1:].isdigit():
                continue
            if vname.startswith("__"):
                continue
            if isinstance(val, str):
                prelude_lines.append(f'let {vname}: string = "{val}";')
            elif isinstance(val, bool):
                prelude_lines.append(f'let {vname}: bool = {"true" if val else "false"};')
            elif isinstance(val, float):
                prelude_lines.append(f'let {vname}: double = {val};')
            elif isinstance(val, int):
                prelude_lines.append(f'let {vname}: int = {val};')
            elif val is None:
                prelude_lines.append(f'let {vname}: *int = null;')

        prelude_code = "\n".join(prelude_lines)

        # Check if code is a top-level function, struct, or variable declaration
        is_declaration = (
            stripped.startswith("fn ") or
            stripped.startswith("struct ") or
            stripped.startswith("enum ") or
            stripped.startswith("union ") or
            stripped.startswith("let ") or
            stripped.startswith("const ")
        )

        if is_declaration and not stripped.startswith("let ") and not stripped.startswith("const "):
            # Top-level item (fn, struct, etc.) -> accumulate and register
            test_source = (
                self.accumulated_includes + "\n" +
                prelude_code + "\n" +
                self.accumulated_declarations + "\n" +
                code
            )
            try:
                processed = self.preprocessor.process(test_source)
                tokens = Lexer(processed).tokenize()
                ast = Parser(tokens).parse()
                SemanticAnalyzer().analyze(ast)
                ir_mod = IRGenerator().generate(ast)

                # Update accumulated declarations
                self.accumulated_declarations += "\n" + code
                self.accumulated_source_prefix += "\n" + code
                # Update VM function table
                for f in ir_mod.functions:
                    self.vm.functions[f.name] = f

                self.last_ir = str(ir_mod)
                self.last_ast = ast
                name_guess = stripped.split()[1].split("(")[0]
                print(f"{ANSI_GREEN}[Registered: {name_guess}]{ANSI_RESET}")
            except (LexerError, ParserError, SemanticError) as e:
                print(f"{ANSI_RED}[ERROR] {e}{ANSI_RESET}")
            return

        # It's an expression or statement! Wrap in anonymous runner function
        is_let = stripped.startswith("let ") or stripped.startswith("const ")
        let_var_name = None
        if is_let:
            parts = stripped.split("=")
            var_part = parts[0].replace("let", "").replace("const", "").strip()
            let_var_name = var_part.split(":")[0].strip()

        # Ensure trailing semicolon if statement
        stmt_code = code.strip()
        if not stmt_code.endswith(";") and not stmt_code.endswith("}"):
            stmt_code += ";"

        # 1. Try evaluating as an expression first:
        # Assign the expression to `let __gpx_repl_val = <expr>;` inside `fn gpx_anon_run() -> int`
        # and retrieve its evaluated value from `self.vm.globals.pop("__gpx_repl_val", None)`.
        is_stmt_keyword = any(stripped.startswith(kw) for kw in (
            "if ", "if(", "while ", "while(", "for ", "for(", "repeat ", "repeat(",
            "switch ", "switch(", "return ", "return;", "break;", "continue;",
            "print(", "printf(", "print "
        ))
        is_assignment = ("=" in stripped and not stripped.startswith("==") and "==" not in stripped.split("=")[0])

        if not is_let and not is_declaration and not is_stmt_keyword and not is_assignment:
            clean_expr = code.strip().rstrip(";")
            wrapped_expr = f"""
{self.accumulated_includes}
{prelude_code}
{self.accumulated_declarations}
fn gpx_anon_run() -> int {{
    let __gpx_repl_val = {clean_expr};
    return 0;
}}
"""
            try:
                proc = self.preprocessor.process(wrapped_expr)
                tokens = Lexer(proc).tokenize()
                ast = Parser(tokens).parse()
                from compiler.monomorphize import Monomorphizer
                ast = Monomorphizer().monomorphize(ast)
                analyzer = SemanticAnalyzer()
                analyzer.analyze(ast)
                ir_mod = IRGenerator().generate(ast)
                opt_ir = IROptimizer().optimize(ir_mod)

                for f in opt_ir.functions:
                    self.vm.functions[f.name] = f

                self.vm.run("gpx_anon_run")
                self.last_ir = str(opt_ir)
                self.last_ast = ast

                if "__gpx_repl_val" in self.vm.globals:
                    res = self.vm.globals.pop("__gpx_repl_val")
                    res_type = type(res).__name__
                    if isinstance(res, str):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_GREEN}\"{res}\"{ANSI_RESET} {ANSI_GRAY}[string]{ANSI_RESET}")
                    elif isinstance(res, bool):
                        b_str = f"{ANSI_GREEN}true{ANSI_RESET}" if res else f"{ANSI_RED}false{ANSI_RESET}"
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {b_str} {ANSI_GRAY}[bool]{ANSI_RESET}")
                    elif isinstance(res, HeapPointer):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_CYAN}<HeapPointer #{res.block.block_id}+{res.offset}>{ANSI_RESET}")
                    elif isinstance(res, Pointer):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_CYAN}<Pointer &{res.key}>{ANSI_RESET}")
                    elif isinstance(res, float):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_YELLOW}{res}{ANSI_RESET} {ANSI_GRAY}[double]{ANSI_RESET}")
                    elif isinstance(res, int):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_YELLOW}{res}{ANSI_RESET} {ANSI_GRAY}[int]{ANSI_RESET}")
                    elif isinstance(res, dict):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_CYAN}{res}{ANSI_RESET} {ANSI_GRAY}[struct]{ANSI_RESET}")
                    elif isinstance(res, list):
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_CYAN}{res}{ANSI_RESET} {ANSI_GRAY}[array]{ANSI_RESET}")
                    elif res is not None:
                        print(f"{ANSI_BOLD}=>{ANSI_RESET} {ANSI_YELLOW}{res}{ANSI_RESET} {ANSI_GRAY}[{res_type}]{ANSI_RESET}")
                return
            except Exception:
                pass  # Fall through to statement execution in gpx_anon_run

        # 2. Execute as a statement block in gpx_anon_run
        wrapped = f"""
{self.accumulated_includes}
{prelude_code}
{self.accumulated_declarations}
fn gpx_anon_run() -> int {{
    {stmt_code}
    return 0;
}}
"""
        try:
            proc = self.preprocessor.process(wrapped)
            tokens = Lexer(proc).tokenize()
            ast = Parser(tokens).parse()
            from compiler.monomorphize import Monomorphizer
            ast = Monomorphizer().monomorphize(ast)
            analyzer = SemanticAnalyzer()
            analyzer.analyze(ast)
            ir_mod = IRGenerator().generate(ast)
            opt_ir = IROptimizer().optimize(ir_mod)

            for f in opt_ir.functions:
                self.vm.functions[f.name] = f

            self.vm.run("gpx_anon_run")
            self.last_ir = str(opt_ir)
            self.last_ast = ast

            if is_let and let_var_name:
                self.accumulated_source_prefix += "\n" + stmt_code
                print(f"{ANSI_GREEN}{let_var_name} declared.{ANSI_RESET}")

        except (LexerError, ParserError, SemanticError, VMError) as e:
            print(f"{ANSI_RED}[ERROR] {e}{ANSI_RESET}")
        except Exception as e:
            print(f"{ANSI_RED}[ERROR] {e}{ANSI_RESET}")
