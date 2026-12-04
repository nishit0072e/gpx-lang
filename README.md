<p align="center">
  <img src="assets/gpx-logo.svg" alt="GPX Systems Programming Language" width="100%">
</p>

<h1 align="center">GPX — Guided Programming eXperience</h1>

<p align="center">
  <b>Open-Source, Multi-Backend Systems Language with Bare-Metal Speed, Transparent TAC IR &amp; Time-Travel Debugging</b><br>
  <i>Created by <b><a href="https://github.com/nishit0072e">Nishit (@nishit0072e)</a></b> • Official Site &amp; Docs: <a href="https://gpx-lang.vercel.app/">https://gpx-lang.vercel.app/</a></i>
</p>

<p align="center">
  <a href="https://gpx-lang.vercel.app/"><img src="https://img.shields.io/badge/WEBSITE_%26_DOCS-GPX--LANG.VERCEL.APP-00f2fe?logo=vercel&logoColor=white&style=for-the-badge" alt="Live Documentation"></a>
  <a href="https://github.com/nishit0072e/gpx-lang/releases"><img src="https://img.shields.io/github/v/release/nishit0072e/gpx-lang?color=7928ca&label=RELEASE&logo=github&style=for-the-badge" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/LICENSE-MIT-10b981.svg?style=for-the-badge" alt="MIT License"></a>
  <a href="https://github.com/nishit0072e/gpx-lang/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/nishit0072e/gpx-lang/ci.yml?branch=master&label=CI%20TESTS&logo=github&style=for-the-badge&color=059669" alt="CI Tests"></a>
  <a href="https://github.com/nishit0072e/gpx-lang/actions/workflows/docs.yml"><img src="https://img.shields.io/github/actions/workflow/status/nishit0072e/gpx-lang/docs.yml?branch=master&label=PDF%20SPEC&logo=latex&style=for-the-badge&color=06b6d4" alt="Docs PDF Status"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/PYTHON-3.10%2B-2563eb.svg?logo=python&logoColor=white&style=for-the-badge" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/TARGETS-C%20%7C%20RV32IM%20%7C%20WASM%20%7C%20IR%20VM-d97706.svg?style=for-the-badge" alt="Targets">
  <img src="https://img.shields.io/badge/TEST%20SUITE-239%20CASES-0284c7.svg?style=for-the-badge" alt="239 Tests">
  <img src="https://img.shields.io/badge/OPEN%20SOURCE-PRs%20WELCOME-db2777.svg?style=for-the-badge" alt="Open Source">
</p>

<p align="center">
  <a href="https://gpx-lang.vercel.app/"><img src="https://img.shields.io/badge/🌐_Live_Docs_&_Portal-0ea5e9?style=for-the-badge" alt="Live Website & Docs"></a>
  <a href="https://github.com/nishit0072e/gpx-lang/releases/latest"><img src="https://img.shields.io/badge/⬇%20Download_Latest-0072ff?style=for-the-badge" alt="Download Latest"></a>
  <a href="docs/TUTORIAL.md"><img src="https://img.shields.io/badge/📖_10_Min_Tutorial-7928ca?style=for-the-badge" alt="10 Min Tutorial"></a>
  <a href="https://github.com/nishit0072e/gpx-lang/issues/new"><img src="https://img.shields.io/badge/🐛_Report_Issue-dc2626?style=for-the-badge" alt="Report Issue"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/🤝_Contribute-059669?style=for-the-badge" alt="Contribute"></a>
</p>

---

## 🧭 Explore GPX

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🌐 Official Website &amp; Interactive Docs</h3>
      <p>Browse full interactive documentation, architecture explorer, and stdlib guides online — also bundled offline via <code>gpx doc --serve</code>.</p>
      <a href="https://gpx-lang.vercel.app/"><img src="https://img.shields.io/badge/Open_Docs_Portal_→-0ea5e9?logo=vercel&logoColor=white&style=for-the-badge" alt="Live Docs Portal"></a>
    </td>
    <td width="50%" valign="top">
      <h3>⚡ 60-Second Quickstart</h3>
      <p>Write and execute your first GPX program in the built-in Virtual Machine or compile straight to a native binary.</p>
      <a href="#-60-second-quickstart"><img src="https://img.shields.io/badge/Start_Coding_→-0284c7?style=for-the-badge" alt="Quickstart"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>📘 10-Minute Interactive Tutorial</h3>
      <p>Learn GPX variables, loops, OOP structs, operator overloading, standard libraries, and step debugging step-by-step.</p>
      <a href="docs/TUTORIAL.md"><img src="https://img.shields.io/badge/Read_Tutorial_→-7928ca?style=for-the-badge" alt="Read Tutorial"></a>
    </td>
    <td width="50%" valign="top">
      <h3>🛠️ CLI, Tooling &amp; Package Manager</h3>
      <p>Project scaffolding (<code>gpx new</code>), formatter (<code>gpx fmt</code>), static linter (<code>gpx lint</code>), and offline docs (<code>gpx doc --serve</code>).</p>
      <a href="docs/cli-guide.md"><img src="https://img.shields.io/badge/CLI_Reference_→-059669?style=for-the-badge" alt="CLI Guide"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔬 Time-Travel Debugger &amp; REPL</h3>
      <p>Inspect tokens, AST, TAC IR, heap memory, and live RISC-V RV32IM register maps before flashing hardware.</p>
      <a href="docs/repl-guide.md"><img src="https://img.shields.io/badge/Debugger_Guide_→-d97706?style=for-the-badge" alt="REPL & Debugger"></a>
    </td>
    <td width="50%" valign="top">
      <h3>🧩 VS Code &amp; Antigravity Extension</h3>
      <p>Syntax highlighting, code snippets, integrated LSP diagnostics, and native DAP step debugging out of the box.</p>
      <a href="editors/vscode/README.md"><img src="https://img.shields.io/badge/Get_IDE_Plugin_→-2563eb?style=for-the-badge" alt="IDE Extension"></a>
    </td>
  </tr>
</table>

---

## ⚡ 60-Second Quickstart

### 1. Create `hello.gpx`
```gpx
fn main() -> int {
    print("Hello from GPX!");
    return 0;
}
```

### 2. Run It Immediately
```bash
# 1. Execute directly in the zero-setup IR Virtual Machine:
gpx hello.gpx --run

# 2. Or compile to a standalone native binary:
gpx hello.gpx -o hello.exe
./hello.exe

# 3. Or scaffold a complete project package:
gpx new my_app
cd my_app && gpx pkg run

# 4. Or launch the interactive REPL shell:
gpx
```

> 📖 **New to GPX?** Visit the [live interactive documentation site](https://gpx-lang.vercel.app/), follow the [10-Minute Beginner Tutorial](docs/TUTORIAL.md), or browse the [53+ runnable examples](examples/).

---

<a id="the-vision"></a>
> ### 💡 The Founder's Keynote
> *"Most people look at compilers and see cold, impenetrable black boxes. We looked at them and asked an audacious question: What if compiling code wasn't a chore, but an exhilarating journey of discovery? What if every developer could peek behind the curtain of modern silicon and feel the raw pulse of the machine?*
>
> *GPX was not born out of a checklist. It was born out of an insatiable obsession with how code comes alive. It stands for the **Guided Programming eXperience** — because the future belongs to builders who dare to master the machine from first principles."*
>
> — **Nishit (@nishit0072e)**, Creator &amp; Lead Architect

---

## Overview

**GPX (Guided Programming eXperience)** is a statically-typed systems programming language designed for bare-metal performance without sacrificing clarity, tooling ergonomics, or educational transparency.

Every compiler phase — tokenization, AST parsing, semantic checking with searchable `error[EXXX]` codes and *"Did you mean...?"* suggestions, Three-Address Code (TAC) IR optimizations, and target emission (Native C99/C17, Bare-Metal RISC-V RV32IM, WebAssembly, and the built-in VM) — can be inspected directly from the CLI.

### Feature Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <b>🧭 Transparent Compiler Pipeline</b>
      <ul>
        <li>Inspect every phase with single flags: <code>--tokens</code>, <code>--ast</code>, <code>--check</code>, <code>--ir</code>, <code>--opt</code>, <code>--inspect</code></li>
        <li>Searchable diagnostic codes (<code>error[E001]</code>–<code>error[E044]</code>) with Levenshtein typo suggestions</li>
        <li>Optimizer passes: constant folding, algebraic simplification, dead-code elimination</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <b>⚙️ Multi-Backend Code Generation</b>
      <ul>
        <li><b>Native Binaries:</b> Universal C emitter via GCC / Clang (<code>-O2</code>)</li>
        <li><b>Embedded RISC-V:</b> Bare-metal RV32IM assembly + <code>--reg</code> &amp; <code>--mem</code> pre-flash simulator</li>
        <li><b>WebAssembly:</b> Binary <code>.wasm</code> &amp; <code>.wat</code> emission with Node.js runner</li>
        <li><b>Instant IR VM:</b> Sub-millisecond execution with <code>--run</code> and <code>--debug</code></li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <b>🧰 All-in-One Developer Toolchain</b>
      <ul>
        <li><code>gpx new</code> / <code>gpx pkg</code>: Templates (<code>cli</code>, <code>lib</code>, <code>riscv</code>, <code>web</code>), dependencies, test runner &amp; bundling</li>
        <li><code>gpx fmt</code> &amp; <code>gpx lint</code>: Canonical formatting and static analysis</li>
        <li><code>gpx doc --serve</code>: Offline terminal search &amp; interactive HTML docs portal</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <b>📦 Rich Zero-Dependency Stdlib</b>
      <ul>
        <li><b>OOP &amp; Safety:</b> Interfaces, <code>pub</code>/<code>priv</code> encapsulation, operator overloading, generics</li>
        <li><b>Core &amp; Data:</b> <code>&lt;io.gpx&gt;</code>, <code>&lt;fs.gpx&gt;</code>, <code>&lt;json.gpx&gt;</code>, <code>&lt;datetime.gpx&gt;</code>, <code>&lt;memory.gpx&gt;</code></li>
        <li><b>DSA &amp; Creative:</b> <code>&lt;list.gpx&gt;</code>, <code>&lt;hashmap.gpx&gt;</code>, <code>&lt;graph.gpx&gt;</code>, <code>&lt;tree.gpx&gt;</code>, <code>&lt;draw.gpx&gt;</code>, <code>&lt;sound.gpx&gt;</code></li>
      </ul>
    </td>
  </tr>
</table>

---

## Architecture Pipeline

```text
              GPX Source Code (*.gpx)
                      │
                      ▼
              ┌───────────────┐
              │ Preprocessor  │  #include, #pragma once, modules
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │ Lexer & Parser│  tokens -> AST + Monomorphizer
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │   Semantic    │  types, interfaces, error[E001-E044]
              │   Analysis    │  + "Did you mean?" suggestions
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │  Target-Free  │  Three-Address Code (TAC) IR
              │   IR & Opt    │  constant folding, algebra, DCE
              └───────┬───────┘
                      │
      ┌───────────────┼───────────────┬───────────────┐
      ▼               ▼               ▼               ▼
┌───────────┐   ┌───────────┐   ┌───────────┐   ┌───────────┐
│   IR VM   │   │ C Emitter │   │  RISC-V   │   │WebAssembly│
│ & Debugger│   │(GCC/Clang)│   │  RV32IM   │   │ WASM/WAT  │
└─────┬─────┘   └─────┬─────┘   └─────┬─────┘   └─────┬─────┘
      ▼               ▼               ▼               ▼
 --run / --step  Win / Linux /   Embedded /      Browser /
 & DAP / REPL     macOS Native    VEGA MCU        Node.js
```

---

## Installation &amp; Getting Started

### Option 1: Install from GitHub Source (Full Open Source)
Requires **Python 3.10+** (and GCC or Clang if compiling native executables):
```bash
git clone https://github.com/nishit0072e/gpx-lang.git
cd gpx-lang
pip install -e .
gpx --version
gpx --help
```

### Option 2: Direct `pip install` from GitHub
```bash
pip install git+https://github.com/nishit0072e/gpx-lang.git
```

### Option 3: Standalone Pre-Built Binaries &amp; Wheel Releases
Download pre-compiled binaries (`gpx.exe` for Windows, `gpx` for Linux x86-64, or `.whl`) directly from [GitHub Releases](https://github.com/nishit0072e/gpx-lang/releases).

---

## Compiler CLI Usage

```bash
# Run program immediately in the VM (zero toolchain required)
gpx examples/13_beginner_friendly_syntax.gpx --run

# Compile to a native executable (Windows .exe / Linux ELF)
gpx examples/03_fibonacci.gpx -o fib.exe
./fib.exe

# Launch interactive Time-Travel Step Debugger & Memory Inspector
gpx examples/07_pointers_and_recursion.gpx --debug

# Simulate RISC-V RV32IM registers & pre-flash silicon memory budget
gpx examples/12_systems_enums_and_math.gpx --reg
gpx examples/12_systems_enums_and_math.gpx --mem

# Compile to standalone WebAssembly (.wasm) and execute via Node.js
gpx examples/44_webassembly_demo.gpx --target wasm --run

# Inspect compilation stages (Tokens, AST, TAC IR + Optimizer passes)
gpx examples/01_arithmetic.gpx --inspect

# Tooling workflows: scaffold, format, lint, offline docs, and LSP/DAP
gpx new my_project
gpx fmt examples/
gpx lint examples/
gpx doc --serve
gpx --lsp
```

---

## Repository Structure

```text
gpx-lang/
├── .github/workflows/
│   ├── ci.yml                 # Automated cross-platform test suite (Ubuntu & Windows)
│   └── docs.yml               # Automated LaTeX PDF specification builder
├── assets/
│   └── gpx-logo.svg           # Official GPX vector branding banner
├── compiler/                  # Complete open-source compiler & tooling in Python
│   ├── main.py                # CLI driver, subcommands (pkg, fmt, lint, doc, upgrade)
│   ├── lexer.py & parser.py   # Tokenizer and recursive-descent parser
│   ├── semantic.py            # Type checker, OOP validation & error[EXXX] diagnostics
│   ├── ir.py & optimizer.py   # Target-agnostic TAC IR & optimization passes
│   ├── ir_vm.py & debugger.py # In-memory VM & time-travel step debugger
│   ├── repl.py & tutorial.py  # Persistent-history REPL & interactive adventure mode
│   ├── lsp.py & dap.py        # Language Server Protocol & Debug Adapter Protocol
│   ├── backends/              # Native C, RISC-V RV32IM, and WebAssembly (WASM/WAT)
│   ├── docs_static/           # Bundled prebuilt offline React docs served by `gpx doc`
│   └── include/               # Bundled standard library headers for package installs
├── docs/
│   ├── TUTORIAL.md            # Hands-on 10-minute beginner tutorial
│   ├── offline/index.html     # Standalone single-file offline documentation portal
│   ├── gpx-specification.tex  # Formal LaTeX language & architecture manual
│   ├── language-spec.md       # EBNF grammar, type system & memory model
│   ├── cli-guide.md           # Full CLI flags & toolchain reference
│   ├── repl-guide.md          # Interactive shell & debugger reference
│   └── language-comparison.md # Architectural comparison vs C, Rust, Go & Zig
├── docs-site/                 # Next.js / React interactive documentation & portal source
├── editors/vscode/            # Official VS Code & Antigravity extension source + VSIX
├── examples/                  # 53+ curated programs (syntax, DSA, OOP, audio, turtle, WASM)
├── include/                   # Standard library headers (io, fs, json, datetime, math, etc.)
├── tests/                     # 239 unit & integration tests across compiler subsystems
├── CONTRIBUTING.md            # Development setup, style rules & PR guidelines
├── LICENSE                    # MIT License
├── pyproject.toml             # PEP 621 package configuration
└── README.md                  # Project landing page
```

---

## Documentation &amp; Community

* 🌐 [**Official Interactive Docs &amp; Website**](https://gpx-lang.vercel.app/) — Live GPX portal (`https://gpx-lang.vercel.app/`) built with Next.js/React &amp; Three.js.
* 📖 [**10-Minute Beginner Tutorial**](docs/TUTORIAL.md) — Start from zero and run real GPX programs right away.
* 📘 [**Formal Language Manual (LaTeX / PDF)**](docs/gpx-specification.tex) — Complete academic and architectural reference.
* 📐 [**EBNF Grammar &amp; Memory Model**](docs/language-spec.md) — Types, pointers, scoping, and ABI rules.
* 🛠️ [**CLI &amp; Toolchain Guide**](docs/cli-guide.md) — Commands, flags, debugging, and backend emission.
* 💻 [**REPL &amp; Step Debugger Guide**](docs/repl-guide.md) — Live session workflow, audio synth, and DAP.
* ⚖️ [**Language Comparison**](docs/language-comparison.md) — How GPX compares to C, Rust, Go, and Zig.
* 🤝 [**Contributing Guide**](CONTRIBUTING.md) — Run tests locally and open your first pull request!

---

## License

**MIT License** — Copyright (c) 2026 Nishit ([@nishit0072e](https://github.com/nishit0072e))

This project is open source and licensed under the [MIT License](LICENSE). You are free to use, copy, modify, merge, publish, distribute, sublicense, and sell copies of the Software.
