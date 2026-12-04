"""
Main CLI Driver for the GPX Compiler.
"""

import sys
import argparse
from pathlib import Path
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError


def format_ast(node, indent=0) -> str:
    """Pretty-print an AST tree with clean hierarchy indentation."""
    spacing = "  " * indent
    if hasattr(node, "__dataclass_fields__"):
        class_name = node.__class__.__name__
        lines = [f"{spacing}{class_name}:"]
        for field in node.__dataclass_fields__:
            val = getattr(node, field)
            if isinstance(val, list):
                lines.append(f"{spacing}  {field}: [")
                for item in val:
                    lines.append(format_ast(item, indent + 2))
                lines.append(f"{spacing}  ]")
            elif hasattr(val, "__dataclass_fields__"):
                lines.append(f"{spacing}  {field}:")
                lines.append(format_ast(val, indent + 2))
            else:
                lines.append(f"{spacing}  {field}: {val!r}")
        return "\n".join(lines)
    return f"{spacing}{node!r}"


def main():
    # 1. Package Manager subcommands: gpx pkg / gpx pm / gpx package
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("pkg", "pm", "package"):
        from compiler.pkg import PackageManager
        sub = sys.argv[2].lower() if len(sys.argv) > 2 else "list"
        args = sys.argv[3:]
        curr = Path.cwd()

        if sub in ("--help", "-h", "help"):
            print("GPX Package Manager (gpx pkg)")
            print("Usage: gpx pkg <subcommand> [options]\n")
            print("Subcommands:")
            print("  init [name] [--template <cli|lib|riscv|web>]   Initialize new package in current directory")
            print("  new <name> [--template <cli|lib|riscv|web>]    Create a new package directory and initialize")
            print("  add <dep> [--path <path>] [--version <ver>]     Add a dependency to gpx.toml")
            print("  remove <dep>                                   Remove a dependency from gpx.toml")
            print("  install                                        Install/link local and remote dependencies")
            print("  list                                           Show project manifest and dependency tree")
            print("  build [--release]                              Build project entry point")
            print("  run [args...]                                  Build and run binary or IR VM")
            print("  test                                           Execute all test suites in tests/")
            print("  pack [output.gpxpkg]                           Package project into offline distribution bundle")
            sys.exit(0)

        if sub == "init":
            name = args[0] if args and not args[0].startswith("-") else None
            tmpl = "cli"
            if "--template" in args:
                idx = args.index("--template")
                if idx + 1 < len(args):
                    tmpl = args[idx + 1]
            PackageManager.init(curr, name=name, template=tmpl)
            sys.exit(0)
        elif sub == "new":
            if not args or args[0] in ("-h", "--help"):
                print("Usage: gpx pkg new <project_name> [--template <cli|lib|riscv|web>]")
                sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
            name = args[0]
            tmpl = "cli"
            if "--template" in args:
                idx = args.index("--template")
                if idx + 1 < len(args):
                    tmpl = args[idx + 1]
            PackageManager.new(name, template=tmpl)
            sys.exit(0)
        elif sub == "add":
            if not args or args[0] in ("-h", "--help"):
                print("Usage: gpx pkg add <dep_name> [--path <path>] [--version <ver>]")
                sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
            dep = args[0]
            p = None
            v = None
            if "--path" in args:
                idx = args.index("--path")
                if idx + 1 < len(args):
                    p = args[idx + 1]
            if "--version" in args:
                idx = args.index("--version")
                if idx + 1 < len(args):
                    v = args[idx + 1]
            PackageManager.add(curr, dep, path=p, version=v)
            sys.exit(0)
        elif sub == "remove":
            if not args or args[0] in ("-h", "--help"):
                print("Usage: gpx pkg remove <dep_name>")
                sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
            PackageManager.remove(curr, args[0])
            sys.exit(0)
        elif sub == "install":
            PackageManager.install(curr)
            sys.exit(0)
        elif sub == "list":
            PackageManager.list_info(curr)
            sys.exit(0)
        elif sub == "build":
            code = PackageManager.build(curr, release="--release" in args)
            sys.exit(code)
        elif sub == "run":
            package_json = curr / "package.json"
            if package_json.is_file():
                try:
                    import json as _json
                    meta = _json.loads(package_json.read_text(encoding="utf-8"))
                except Exception:
                    meta = {}
                if meta.get("name") == "gpx-docs":
                    from compiler.doc_engine import GPXDocEngine
                    repo_root = Path(__file__).resolve().parent.parent
                    port = 8080
                    if "--port" in args:
                        idx = args.index("--port")
                        if idx + 1 < len(args):
                            port = int(args[idx + 1])
                    sys.exit(GPXDocEngine.serve_react_docs(
                        repo_root,
                        project_dir=curr,
                        port=port,
                        open_browser="--no-open" not in args,
                        force="--rebuild" in args,
                    ))
            code = PackageManager.run(curr, run_args=args)
            sys.exit(code)
        elif sub == "test":
            code = PackageManager.test(curr)
            sys.exit(code)
        elif sub == "pack":
            out_tar = Path(args[0]) if args else None
            PackageManager.pack(curr, output_tar=out_tar)
            sys.exit(0)
        else:
            print(f"Unknown package command '{sub}'. Available: init, new, add, remove, install, list, build, run, test, pack")
            sys.exit(1)

    # 2. Fast project creation shortcut: gpx new <project_name>
    elif len(sys.argv) > 1 and sys.argv[1].lower() == "new":
        from compiler.pkg import PackageManager
        args = sys.argv[2:]
        if not args or args[0] in ("-h", "--help"):
            print("Usage: gpx new <project_name> [--template <cli|lib|riscv|web>]")
            sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
        name = args[0]
        tmpl = "cli"
        if "--template" in args:
            idx = args.index("--template")
            if idx + 1 < len(args):
                tmpl = args[idx + 1]
        PackageManager.new(name, template=tmpl)
        sys.exit(0)

    # 2b. Self-update / upgrade command: gpx upgrade
    elif len(sys.argv) > 1 and sys.argv[1].lower() in ("upgrade", "self-update", "update"):
        import subprocess
        print("Updating GPX compiler...")
        try:
            # Try pip install --upgrade from GitHub
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "git+https://github.com/nishit0072e/gpx-lang.git"], check=True)
            print("GPX compiler updated successfully!")
        except subprocess.CalledProcessError:
            print("Failed to update. Try manually: pip install --upgrade git+https://github.com/nishit0072e/gpx-lang.git")
            sys.exit(1)
        sys.exit(0)

    # 3. Offline Documentation Engine: gpx doc / gpx docs
    elif len(sys.argv) > 1 and sys.argv[1].lower() in ("doc", "docs"):
        from compiler.doc_engine import GPXDocEngine
        args = sys.argv[2:]
        repo_root = Path(__file__).resolve().parent.parent
        docs_dir = repo_root / "docs" / "offline"

        if any(a in ("-h", "--help") for a in args):
            print("GPX Offline Documentation Engine (gpx doc)")
            print("Usage: gpx doc [symbol_or_header] [options]\n")
            print("Options:")
            print("  (no args)             Display standard library and guide catalog")
            print("  <query>               Search documentation for matching symbols/APIs")
            print("  --serve [--port N]    Serve the React docs offline (builds once, opens browser)")
            print("  --build [-o <dir>]    Build the static docs site into docs-site/out")
            print("  --rebuild             Force a rebuild before serving")
            print("  --no-open             Do not open the browser automatically")
            print("  --port N              Use a specific port (default: 8080)")
            sys.exit(0)

        port = 8080
        if "--port" in args:
            idx = args.index("--port")
            if idx + 1 < len(args):
                port = int(args[idx + 1])

        if "--serve" in args or "-s" in args:
            exit_code = GPXDocEngine.serve_react_docs(
                repo_root,
                project_dir=Path.cwd(),
                port=port,
                open_browser="--no-open" not in args,
                force="--rebuild" in args,
            )
            sys.exit(exit_code)
        elif "--build" in args:
            out_d = None
            if "-o" in args:
                idx = args.index("-o")
                if idx + 1 < len(args):
                    out_d = Path(args[idx + 1])
            sys.exit(GPXDocEngine.build_docs_bundle(repo_root, output_dir=out_d))
        else:
            query = args[0] if args and not args[0].startswith("-") else None
            GPXDocEngine.search_terminal(query)
            sys.exit(0)

    # 4. Code Formatter: gpx fmt <file> [--check]
    elif len(sys.argv) > 1 and sys.argv[1].lower() in ("fmt", "format"):
        from compiler.fmt import GPXFormatter
        args = sys.argv[2:]
        if not args or args[0] in ("-h", "--help"):
            print("GPX Code Formatter (gpx fmt)")
            print("Usage: gpx fmt <file_or_directory> [--check]")
            sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
        target = Path(args[0])
        check_only = "--check" in args
        files = [target] if target.is_file() else list(target.rglob("*.gpx"))
        all_clean = True
        for f in files:
            clean = GPXFormatter.format_file(f, in_place=not check_only, check_only=check_only)
            if not clean:
                all_clean = False
        sys.exit(0 if all_clean else 1)

    # 5. Linter & Static Analysis: gpx lint <file>
    elif len(sys.argv) > 1 and sys.argv[1].lower() in ("lint", "check-style"):
        from compiler.lint import GPXLinter
        args = sys.argv[2:]
        if not args or args[0] in ("-h", "--help"):
            print("GPX Linter & Static Diagnostic Tool (gpx lint)")
            print("Usage: gpx lint <file_or_directory>")
            sys.exit(0 if args and args[0] in ("-h", "--help") else 1)
        target = Path(args[0])
        files = [target] if target.is_file() else list(target.rglob("*.gpx"))
        total_issues = 0
        for f in files:
            diags = GPXLinter.lint_file(f)
            if diags:
                print(f"--- {f.name} ({len(diags)} diagnostic(s)) ---")
                for d in diags:
                    print(f"  {d}")
                total_issues += len(diags)
        if total_issues == 0:
            print("[OK] All files passed lint inspection with zero diagnostics.")
        else:
            print(f"\nTotal: {total_issues} diagnostic(s) reported.")
        sys.exit(0 if total_issues == 0 else 1)

    # Pre-parse command shortcuts like 'gpx debug file.gpx', 'gpx dap', or 'gpx tutorial'
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("debug", "step"):
        sys.argv.pop(1)
        sys.argv.append("--step")
    elif len(sys.argv) > 1 and sys.argv[1].lower() == "dap":
        sys.argv.pop(1)
        sys.argv.append("--dap")
    elif len(sys.argv) > 1 and sys.argv[1].lower() in ("tutorial", "adventure", "story"):
        sys.argv.pop(1)
        sys.argv.append("--tutorial")

    def print_gpx_help():
        help_text = """GPX - Guided Programming eXperience Compiler (v0.9.1)

Usage:
  gpx <file.gpx> [options]
  gpx <command> [args]
  gpx (runs interactive REPL)

Commands & Tooling:
  new <name>       Quickly scaffold a new GPX project (--template <cli|lib|riscv|web>)
  pkg <cmd>        Manage dependencies, build, test, and pack projects (init, add, run, pack)
  fmt <path>       Format source files to standard canonical style (--check)
  lint <path>      Run static analysis and linter diagnostic checks
  doc [query]      Offline documentation engine & search (--serve, --build)
  upgrade          Update GPX compiler to latest version from GitHub

Interactive & Debugging:
  -i, --repl       Launch interactive GPX REPL shell
  --run            Execute program directly via high-speed IR Virtual Machine
  --step, --debug  Launch Real-Time Memory & Instruction Inspector (time-travel debugger)
  --reg            Display RISC-V 32-bit architectural register map & peripheral telemetry
  --mem            Display Pre-Flash Silicon Memory Map & Hardware Budget Report
  --tutorial       Launch interactive Story/Adventure Tutorial Mode
  --dap            Launch Debug Adapter Protocol server for IDEs
  --lsp            Launch Language Server Protocol for editor integration

Inspection & Pipeline:
  --check          Perform semantic analysis and type checking only
  --tokens         Print lexical token stream and exit
  --ast            Print parsed Abstract Syntax Tree and exit
  --ir             Print Three-Address Code (TAC) IR and exit
  --opt            Run intermediate representation optimization passes
  --inspect        Run complete end-to-end compiler pipeline inspection

Compilation & Targets:
  -o <path>        Output binary, assembly, or C artifact path
  --target <arch>  Compilation target: c (default), riscv, wasm, wat
  --emit           Print generated target code (C, RISC-V, or WAT) to stdout
  --emit-c         Print generated C source code
  --emit-asm       Print generated RISC-V assembly code
  --emit-wat       Print generated WebAssembly Text (WAT)
  --emit-wasm      Emit raw WebAssembly binary (.wasm)
  --save-c         Preserve intermediate generated C files
  -I <dir>         Add include directory to header search path

General:
  -h, --help       Show this categorized help message and exit
  -v, --version    Show compiler version"""
        print(help_text)

    if "-h" in sys.argv or "--help" in sys.argv:
        print_gpx_help()
        sys.exit(0)

    parser = argparse.ArgumentParser(description="GPX Language Compiler (Guided Programming eXperience)", add_help=False)
    parser.print_help = print_gpx_help
    parser.add_argument("-h", "--help", action="store_true", help="Show this help message and exit")
    parser.add_argument("source_file", nargs="?", default=None, help="Path to .gpx source file")
    parser.add_argument("-v", "--version", action="version", version="GPX Compiler v0.9.1 (Guided Programming eXperience)")
    parser.add_argument("--lsp", action="store_true", help="Launch the GPX Language Server (LSP) over stdio")
    parser.add_argument("--dap", action="store_true", help="Launch the GPX Debug Adapter Protocol (DAP) server over stdio")
    parser.add_argument("--tutorial", nargs="?", const="start", default=None, help="Launch interactive Story/Adventure Tutorial Mode")
    parser.add_argument("--repl", "-i", action="store_true", help="Launch interactive GPX REPL shell")
    parser.add_argument("--step", "--debugger", "--debug", "-d", action="store_true", dest="step", help="Launch Real-Time Memory & Instruction Inspector (time-travel step debugger)")
    parser.add_argument("--tokens", action="store_true", help="Print token stream and exit")
    parser.add_argument("--ast", action="store_true", help="Print parsed AST tree and exit")
    parser.add_argument("--check", action="store_true", help="Perform semantic analysis and exit")
    parser.add_argument("--ir", action="store_true", help="Print Three-Address Code (TAC) IR and exit")
    parser.add_argument("--opt", action="store_true", help="Run intermediate representation optimizations")
    parser.add_argument("--run", action="store_true", help="Execute program directly via the IR Virtual Machine")
    parser.add_argument("--riscv", action="store_true", help="Enable RISC-V hardware simulation & target execution environment")
    parser.add_argument("--reg", "--registers", action="store_true", dest="show_reg", help="Display RISC-V 32-bit architectural register map and peripheral telemetry")
    parser.add_argument("--mem", "--memory", action="store_true", dest="show_mem", help="Display Pre-Flash Silicon Memory Map & Hardware Budget Report")
    parser.add_argument("--inspect", action="store_true", dest="inspect", help="End-to-end pipeline inspection (tokens, AST, IR, optimized IR, codegen)")
    parser.add_argument("--target", choices=["c", "riscv", "wasm", "wat"], default="c", help="Target architecture (c, riscv, wasm, or wat; default: c)")
    parser.add_argument("--emit-c", action="store_true", help="Print generated C code to stdout")
    parser.add_argument("--emit-asm", action="store_true", help="Print generated RISC-V assembly to stdout")
    parser.add_argument("--emit-wat", action="store_true", help="Print generated WebAssembly Text (WAT) to stdout")
    parser.add_argument("--emit-wasm", action="store_true", help="Emit raw WebAssembly binary (.wasm) to stdout or output file")
    parser.add_argument("--emit", action="store_true", help="Emit generated target code (C, RISC-V, or WAT) to stdout")
    parser.add_argument("--save-c", action="store_true", help="Preserve the intermediate .c file when compiling to .exe")
    parser.add_argument("-I", "--include", action="append", default=[], dest="include_dirs", help="Add directory to header search path")
    parser.add_argument("-o", "--output", type=str, help="Output file path (.c, .s, or executable)")
    args = parser.parse_args()

    if args.lsp:
        from compiler.lsp import GPXLanguageServer
        server = GPXLanguageServer()
        server.run_stdio()
        sys.exit(0)

    if args.dap:
        from compiler.dap import GPXDebugAdapterServer
        server = GPXDebugAdapterServer()
        server.run_stdio()
        sys.exit(0)

    if args.tutorial:
        from compiler.tutorial import GPXAdventureTutorial
        adv = GPXAdventureTutorial()
        start_ch = int(args.tutorial) if args.tutorial.isdigit() else None
        adv.start(start_ch)
        sys.exit(0)

    # Launch interactive REPL if requested or if no arguments provided
    if args.repl or (not args.source_file and not args.lsp and not args.dap and not args.tutorial):
        from compiler.repl import GPXRepl
        repl = GPXRepl()
        repl.run()
        sys.exit(0)

    file_path = Path(args.source_file)
    if not file_path.is_file():
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    with open(file_path, "r", encoding="utf-8") as f:
        source = f.read()

    # 0. Preprocessing & Header Inclusions
    from compiler.preprocessor import Preprocessor, PreprocessorError
    try:
        preprocessor = Preprocessor(search_paths=args.include_dirs)
        source = preprocessor.process(source, source_file=file_path)
    except PreprocessorError as e:
        print(f"[PREPROCESSOR ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    # 1. Lexical Analysis
    try:
        lexer = Lexer(source)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(f"[LEXER ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    if args.tokens:
        print("=== TOKEN STREAM ===")
        for tok in tokens:
            print(tok)
        return

    # 2. Syntax Analysis (Parsing)
    try:
        parser = Parser(tokens)
        ast = parser.parse()
    except ParserError as e:
        print(f"[PARSER ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    # 2.5 Multi-File Module Resolution & Linkage
    from compiler.module import ModuleManager, ModuleError
    try:
        mod_mgr = ModuleManager()
        ast = mod_mgr.link(ast, source_file=file_path)
    except ModuleError as e:
        print(f"[MODULE ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    # 2.6 Monomorphization of Generic Types & Functions
    from compiler.monomorphize import Monomorphizer
    monomorphizer = Monomorphizer()
    ast = monomorphizer.monomorphize(ast)

    if args.ast:
        print("=== ABSTRACT SYNTAX TREE ===")
        print(format_ast(ast))
        return

    # 3. Semantic Analysis (Type checking & Scopes)
    from compiler.semantic import SemanticAnalyzer, SemanticError
    try:
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
    except SemanticError as e:
        print(f"[SEMANTIC ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    if args.check:
        print(f"[OK] {file_path.name}: Semantic analysis passed.")
        return

    # 4. IR Generation (Three-Address Code)
    from compiler.ir import IRGenerator
    ir_gen = IRGenerator()
    raw_ir = ir_gen.generate(ast)
    ir_module = raw_ir

    # 5. Middle-End Optimization Pass
    from compiler.optimizer import IROptimizer
    optimizer = IROptimizer()
    opt_ir = optimizer.optimize(raw_ir)

    if args.opt:
        ir_module = opt_ir

    # 6. End-to-end Pipeline Inspection (--inspect / --debug)
    if args.inspect:
        print("=" * 60)
        print(f"PIPELINE INSPECTION: {file_path.name}")
        print("=" * 60)
        print("\n[STAGE 1: TOKENS]")
        for tok in tokens[:25]:
            print(f"  {tok}")
        if len(tokens) > 25:
            print(f"  ... and {len(tokens) - 25} more tokens.")

        print("\n[STAGE 2: ABSTRACT SYNTAX TREE]")
        print(format_ast(ast))

        print("\n[STAGE 3: RAW THREE-ADDRESS CODE (TAC) IR]")
        print(raw_ir)

        print("\n[STAGE 4: OPTIMIZED THREE-ADDRESS CODE (TAC) IR]")
        print(opt_ir)

        from compiler.backends.codegen_c import CCodeGen
        print("\n[STAGE 5: GENERATED C CODE]")
        print(CCodeGen().generate(opt_ir))

        from compiler.backends.codegen_riscv import RISCVCodeGen
        print("\n[STAGE 6: GENERATED RISC-V ASSEMBLY]")
        print(RISCVCodeGen().generate(opt_ir))

        from compiler.backends.codegen_wasm import WASMCodeGen
        print("\n[STAGE 7: GENERATED WEBASSEMBLY (WAT)]")
        print(WASMCodeGen().generate_wat(opt_ir))
        print("=" * 60)
        return

    if args.ir:
        opt_label = " (OPTIMIZED)" if args.opt else ""
        print(f"=== THREE-ADDRESS CODE (TAC) IR{opt_label} ===")
        print(ir_module)
        return

    # 6.5 Pre-Flash Silicon Memory Analysis (if --mem requested)
    if args.show_mem:
        from compiler.memory_analyzer import MemoryAnalyzer
        report = MemoryAnalyzer.analyze(opt_ir if args.opt else ir_module)
        report.print_report()
        return

    # 7. Real-Time Memory & Instruction Inspector (if --step / --debug requested)
    if args.step:
        from compiler.debugger import GPXDebugger
        is_baremetal = args.riscv or (args.target == "riscv") or ("<vega/" in source) or ("on_LED" in source)
        dbg = GPXDebugger(ir_module, entry_point="main", enable_riscv_sim=is_baremetal)
        dbg.run_interactive()
        return

    # 8. Execution (if --run or --reg requested)
    if args.run or args.show_reg:
        if args.target in ("wasm", "wat") and not args.show_reg:
            from compiler.backends.codegen_wasm import WASMCodeGen
            codegen_wasm = WASMCodeGen()
            wasm_bytes = codegen_wasm.generate_wasm(opt_ir if args.opt else ir_module)
            code, out = codegen_wasm.run_node(wasm_bytes, entry_point="main")
            if out:
                sys.stdout.write(out)
            if code != 0:
                print(f"[Program exited with code: {code}]")
            return

        from compiler.ir_vm import IRVirtualMachine, VMError
        enable_riscv = args.riscv or args.show_reg or (args.target == "riscv")
        # Always run optimized IR for best VM execution performance if requested
        vm = IRVirtualMachine(ir_module, enable_riscv_sim=enable_riscv)
        try:
            ret = vm.run("main")
            if ret is not None:
                print(f"[Program returned: {ret}]")
            if args.show_reg and vm.riscv_sim:
                vm.riscv_sim.dump_register_map()
        except VMError as e:
            print(f"[RUNTIME ERROR] {e}", file=sys.stderr)
            if args.show_reg and vm.riscv_sim:
                vm.riscv_sim.dump_register_map()
            sys.exit(1)
        return

    # If --riscv was specified without --run or --reg, default target to riscv
    if args.riscv and args.target == "c":
        args.target = "riscv"

    # 9. Backend Code Generation
    from compiler.backends.codegen_c import CCodeGen
    from compiler.backends.codegen_riscv import RISCVCodeGen
    from compiler.backends.codegen_wasm import WASMCodeGen

    if args.emit_c:
        print(CCodeGen().generate(opt_ir if args.opt else ir_module))
        return

    if args.emit_asm or (args.emit and args.target == "riscv"):
        print(RISCVCodeGen().generate(opt_ir if args.opt else ir_module))
        return

    if args.emit_wat or (args.emit and args.target == "wat"):
        print(WASMCodeGen().generate_wat(opt_ir if args.opt else ir_module))
        return

    if args.emit_wasm:
        wasm_bytes = WASMCodeGen().generate_wasm(opt_ir if args.opt else ir_module)
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(wasm_bytes)
            print(f"[OK] Compiled WebAssembly binary -> {out_p}")
        else:
            sys.stdout.buffer.write(wasm_bytes)
        return

    if args.emit and args.target == "c":
        print(CCodeGen().generate(opt_ir if args.opt else ir_module))
        return

    if args.target == "riscv":
        codegen_rv = RISCVCodeGen()
        target_code = codegen_rv.generate(opt_ir if args.opt else ir_module)
        if args.output:
            out_p = Path(args.output)
            out_p.write_text(target_code, encoding="utf-8")
            print(f"[OK] Generated RISC-V assembly -> {out_p}")
            return
        print(target_code)

    elif args.target == "wat":
        codegen_wasm = WASMCodeGen()
        target_code = codegen_wasm.generate_wat(opt_ir if args.opt else ir_module)
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(target_code, encoding="utf-8")
            print(f"[OK] Generated WebAssembly Text -> {out_p}")
            return
        print(target_code)

    elif args.target == "wasm":
        codegen_wasm = WASMCodeGen()
        wasm_bytes = codegen_wasm.generate_wasm(opt_ir if args.opt else ir_module)
        if args.output:
            out_p = Path(args.output)
            if not out_p.suffix:
                out_p = out_p.with_suffix(".wasm")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(wasm_bytes)
            print(f"[OK] Compiled WebAssembly binary -> {out_p}")
            return
        print(f"[OK] {file_path.name}: Compiled to target 'wasm' ({len(wasm_bytes)} bytes, {len(ir_module.functions)} functions). Use -o <file.wasm> to output binary or --emit-wat to view text format.")

    else:  # Target: C (Default)
        codegen_c = CCodeGen()
        target_code = codegen_c.generate(opt_ir if args.opt else ir_module)

        is_baremetal = (
            args.riscv or
            args.target == "riscv" or
            (args.output is not None and Path(args.output).suffix.lower() in (".bin", ".elf", ".hex")) or
            "on_LED" in source or
            "<vega/" in source
        )

        if args.output:
            out_p = Path(args.output)
            # If user explicitly requested transpiled C source
            if out_p.suffix.lower() in (".c", ".h"):
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_text(target_code, encoding="utf-8")
                print(f"[OK] Transpiled C code -> {out_p}")
                return

            import tempfile
            import os

            # RISC-V Bare-metal cross-compilation pipeline
            if is_baremetal:
                sdk_incs = [Path(p) for p in args.include_dirs]
                cur = Path.cwd()
                for p in [cur, cur.parent, cur.parent.parent, cur.parent.parent.parent, Path(__file__).resolve().parent.parent]:
                    sdk_gpx = p / "vega-sdk-gpx" / "include"
                    if sdk_gpx.exists() and sdk_gpx not in sdk_incs:
                        sdk_incs.append(sdk_gpx)

                out_p.parent.mkdir(parents=True, exist_ok=True)
                if args.save_c:
                    c_path = out_p.with_suffix(".c")
                    c_path.write_text(target_code, encoding="utf-8")
                    res = CCodeGen.compile_riscv_baremetal(c_path, out_p, include_dirs=sdk_incs)
                    if res.returncode != 0:
                        print(f"[COMPILATION ERROR] {res.stderr}", file=sys.stderr)
                        sys.exit(1)
                    print(f"[OK] RISC-V Bare-metal binary generated successfully -> {out_p}")
                    print(f"[OK] Intermediate C code preserved -> {c_path}")
                else:
                    with tempfile.NamedTemporaryFile(suffix=".c", delete=False) as tmp_c:
                        tmp_c.write(target_code.encode("utf-8"))
                        tmp_c_path = Path(tmp_c.name)

                    try:
                        res = CCodeGen.compile_riscv_baremetal(tmp_c_path, out_p, include_dirs=sdk_incs)
                        if res.returncode != 0:
                            print(f"[COMPILATION ERROR] {res.stderr}", file=sys.stderr)
                            sys.exit(1)
                        print(f"[OK] RISC-V Bare-metal binary generated successfully -> {out_p}")
                    finally:
                        if tmp_c_path.exists():
                            try:
                                os.remove(tmp_c_path)
                            except OSError:
                                pass
                return

            # Otherwise, compile directly to native machine binary (Windows .exe, Linux ELF, macOS Mach-O)
            # On Windows, automatically append .exe if no extension was provided
            if sys.platform == "win32" and not out_p.suffix:
                out_p = out_p.with_suffix(".exe")

            out_p.parent.mkdir(parents=True, exist_ok=True)

            if args.save_c:
                c_path = out_p.with_suffix(".c")
                c_path.write_text(target_code, encoding="utf-8")
                res = CCodeGen.compile_to_binary(c_path, out_p)
                if res.returncode != 0:
                    print(f"[COMPILATION ERROR] {res.stderr}", file=sys.stderr)
                    sys.exit(1)
                print(f"[OK] Native binary compiled successfully -> {out_p}")
                print(f"[OK] Intermediate C code preserved -> {c_path}")
            else:
                with tempfile.NamedTemporaryFile(suffix=".c", delete=False) as tmp_c:
                    tmp_c.write(target_code.encode("utf-8"))
                    tmp_c_path = Path(tmp_c.name)

                try:
                    res = CCodeGen.compile_to_binary(tmp_c_path, out_p)
                    if res.returncode != 0:
                        print(f"[COMPILATION ERROR] {res.stderr}", file=sys.stderr)
                        sys.exit(1)
                    print(f"[OK] Native binary compiled successfully -> {out_p}")
                finally:
                    if tmp_c_path.exists():
                        try:
                            os.remove(tmp_c_path)
                        except OSError:
                            pass
            return

        target_display = "riscv" if is_baremetal else args.target
        target_msg = ".bin, .elf, or .hex firmware" if is_baremetal else "binary or source"
        print(f"[OK] {file_path.name}: Compiled to target '{target_display}' ({len(ir_module.functions)} functions). Use -o to output {target_msg}.")


if __name__ == "__main__":
    main()
