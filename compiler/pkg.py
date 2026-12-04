"""
GPX Package Manager & Project Tooling (compiler/pkg.py)
Provides project scaffolding, dependency management, building, running, testing, and packaging.
"""

from __future__ import annotations
import os
import sys
import json
import shutil
import tarfile
from pathlib import Path
from typing import Dict, Any, List, Optional


class GPXProjectManifest:
    """Manages the gpx.toml or gpx.json project manifest file."""

    DEFAULT_NAME = "gpx_project"
    DEFAULT_VERSION = "0.1.0"

    def __init__(self, data: Optional[Dict[str, Any]] = None, path: Optional[Path] = None):
        self.path = path or Path("gpx.json")
        self.data = data or {
            "package": {
                "name": self.DEFAULT_NAME,
                "version": self.DEFAULT_VERSION,
                "authors": ["GPX Developer"],
                "description": "A high-performance GPX application",
                "entry": "src/main.gpx",
                "template": "cli"
            },
            "dependencies": {},
            "build": {
                "target": "c",
                "output": f"bin/{self.DEFAULT_NAME}.exe",
                "opt": True
            }
        }

    @classmethod
    def load(cls, project_dir: Path) -> "GPXProjectManifest":
        json_path = project_dir / "gpx.json"
        toml_path = project_dir / "gpx.toml"

        if json_path.exists():
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return cls(data, json_path)
            except Exception as e:
                raise ValueError(f"Failed to parse gpx.json: {e}")
        elif toml_path.exists():
            data = cls._parse_simple_toml(toml_path.read_text(encoding="utf-8"))
            return cls(data, toml_path)
        else:
            raise FileNotFoundError(f"No gpx.json or gpx.toml found in {project_dir.resolve()}")

    def save(self, path: Optional[Path] = None) -> None:
        target_path = path or self.path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        if target_path.suffix == ".toml":
            target_path.write_text(self._to_toml_string(), encoding="utf-8")
        else:
            with open(target_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)

    @property
    def name(self) -> str:
        return self.data.get("package", {}).get("name", self.DEFAULT_NAME)

    @property
    def version(self) -> str:
        return self.data.get("package", {}).get("version", self.DEFAULT_VERSION)

    @property
    def entry(self) -> str:
        return self.data.get("package", {}).get("entry", "src/main.gpx")

    @property
    def target(self) -> str:
        return self.data.get("build", {}).get("target", "c")

    @property
    def output(self) -> str:
        return self.data.get("build", {}).get("output", f"bin/{self.name}.exe")

    @property
    def dependencies(self) -> Dict[str, Any]:
        return self.data.get("dependencies", {})

    @staticmethod
    def _parse_simple_toml(text: str) -> Dict[str, Any]:
        """Simple fallback TOML parser for standard [section] key = value configurations."""
        result: Dict[str, Any] = {}
        current_section = result
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                sec_name = line[1:-1].strip()
                result[sec_name] = {}
                current_section = result[sec_name]
            elif "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                # strip quotes or cast
                if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                    val = v[1:-1]
                elif v.lower() == "true":
                    val = True
                elif v.lower() == "false":
                    val = False
                elif v.isdigit():
                    val = int(v)
                elif v.startswith("[") and v.endswith("]"):
                    items = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
                    val = items
                elif v.startswith("{") and v.endswith("}"):
                    try:
                        val = json.loads(v)
                    except Exception:
                        val = {}
                        inner = v[1:-1].strip()
                        for pair in inner.split(","):
                            if "=" in pair:
                                pk, pv = pair.split("=", 1)
                                val[pk.strip().strip('"').strip("'")] = pv.strip().strip('"').strip("'")
                            elif ":" in pair:
                                pk, pv = pair.split(":", 1)
                                val[pk.strip().strip('"').strip("'")] = pv.strip().strip('"').strip("'")
                else:
                    val = v
                current_section[k] = val
        return result

    def _to_toml_string(self) -> str:
        lines = []
        for sec, items in self.data.items():
            if isinstance(items, dict):
                lines.append(f"[{sec}]")
                for k, v in items.items():
                    if isinstance(v, str):
                        lines.append(f'{k} = "{v}"')
                    elif isinstance(v, bool):
                        lines.append(f'{k} = {"true" if v else "false"}')
                    elif isinstance(v, list):
                        formatted = ", ".join(f'"{x}"' for x in v)
                        lines.append(f'{k} = [{formatted}]')
                    elif isinstance(v, dict):
                        lines.append(f'{k} = {json.dumps(v)}')
                    else:
                        lines.append(f'{k} = {v}')
                lines.append("")
        return "\n".join(lines).strip() + "\n"


class PackageManager:
    """Core GPX Package Manager functionality."""

    TEMPLATES = {
        "cli": {
            "main": """// ============================================================================
// GPX CLI Application Entry Point
// ============================================================================

#include <io.gpx>
#include <string.gpx>
#include <datetime.gpx>

fn main(): int {
    let dt = DateTime::now();
    print("Welcome to GPX Application!");
    print("Started at:", dt.format());
    return 0;
}
""",
            "test": """// Test for CLI Application
#include <test.gpx>

fn main(): int {
    let suite = TestSuite::new();
    suite.assert_true(1 == 1, "Basic Sanity Check");
    suite.summary();
    return 0;
}
"""
        },
        "lib": {
            "main": """// ============================================================================
// GPX Library Module
// ============================================================================

#pragma once

pub struct Calculator {
    pub precision: int
}

pub fn (self: *Calculator) add(a: int, b: int) -> int {
    return a + b;
}

pub fn (self: *Calculator) multiply(a: int, b: int) -> int {
    return a * b;
}

pub fn Calculator_new(prec: int) -> Calculator {
    let c: Calculator;
    c.precision = prec;
    return c;
}
""",
            "test": """// Library Unit Tests
#include <test.gpx>
#include "../src/main.gpx"

fn main(): int {
    let suite = TestSuite::new();
    let calc = Calculator_new(2);
    suite.assert_eq(calc.add(10, 20), 30, "Calculator.add");
    suite.assert_eq(calc.multiply(4, 5), 20, "Calculator.multiply");
    suite.summary();
    return 0;
}
"""
        },
        "riscv": {
            "main": """// ============================================================================
// GPX VEGA RISC-V Embedded Bare-Metal Firmware
// ============================================================================

#include <vega/bsp.gpx>

fn main(): int {
    UART0_init(115200);
    print("VEGA Processor Booted Successfully.");

    let led = 31;
    GPIO_set_pin_mode(led, 1);

    let count = 0;
    while count < 5 {
        GPIO_write_pin(led, 1);
        udelay(100000);
        GPIO_write_pin(led, 0);
        udelay(100000);
        count = count + 1;
    }

    print("LED Toggle Sequence Complete.");
    return 0;
}
""",
            "test": """// Test RISC-V Peripheral Simulator
#include <vega/bsp.gpx>

fn main(): int {
    let status = GPIO_read_pin(31);
    return 0;
}
"""
        },
        "web": {
            "main": """// ============================================================================
// GPX WebAssembly Export Module
// ============================================================================

pub fn compute_fibonacci(n: int) -> int {
    if n <= 1 {
        return n;
    }
    return compute_fibonacci(n - 1) + compute_fibonacci(n - 2);
}

pub fn main(): int {
    let res = compute_fibonacci(10);
    print("Fibonacci(10) =", res);
    return res;
}
""",
            "test": """// Test WebAssembly Computation
#include <test.gpx>
#include "../src/main.gpx"

fn main(): int {
    test_assert_eq(compute_fibonacci(10), 55, "Fibonacci 10 check");
    test_summary();
    return 0;
}
"""
        }
    }

    @classmethod
    def _find_docs_bundle(cls) -> Optional[Path]:
        """Locate a prebuilt static documentation site to embed in new projects."""
        repo_root = Path(__file__).resolve().parent.parent
        candidates = [
            repo_root / "docs-site" / "out",
            Path(__file__).resolve().parent / "docs_static",
        ]
        for candidate in candidates:
            if (candidate / "index.html").is_file() and (candidate / "_next").is_dir():
                return candidate
        return None

    @classmethod
    def _bundle_docs(cls, target_dir: Path) -> bool:
        """Copy the prebuilt docs site and write GettingStarted.txt."""
        docs_src = cls._find_docs_bundle()
        if docs_src is None:
            print("[WARN] Prebuilt documentation not found; skipping docs bundle.")
            print("       Run `gpx doc --build` in the GPX source checkout first.")
            return False

        docs_dest = target_dir / "docs"
        try:
            shutil.copytree(docs_src, docs_dest, dirs_exist_ok=True)
        except OSError as exc:
            print(f"[WARN] Could not copy documentation bundle: {exc}")
            return False

        guide = target_dir / "GettingStarted.txt"
        guide.write_text("""GPX OFFLINE DOCUMENTATION
=========================

This project includes a complete, prebuilt copy of the GPX documentation site
in the "docs" folder. It is plain static HTML/CSS/JS: nothing is compiled when
you open it, and Node.js/npm are NOT required to read the docs.

OPEN THE DOCUMENTATION
----------------------
From this project folder run:

    gpx doc --serve

The command starts a local server and opens the docs in your browser
(usually http://127.0.0.1:8080/). The site is served from ./docs exactly as-is,
so it starts instantly and works fully offline.

Useful options:

    gpx doc --serve --port 8090     Use another port
    gpx doc --serve --no-open       Do not open the browser automatically

MANUAL SERVER (no gpx command needed)
-------------------------------------
    python -m http.server 8080 --directory docs

Then open http://127.0.0.1:8080/ in your browser.

Do NOT open docs/index.html directly with file:// - a local HTTP server is
required for correct routing and assets.

WHY IT DOES NOT RECOMPILE
-------------------------
The React documentation site was compiled once into static files. `gpx new`
copies that finished build into this project, so every `gpx doc --serve`
reuses it immediately instead of running npm/Next.js again.

UPDATING OR REGENERATING THE DOCS
---------------------------------
Full GPX source checkout only:

    gpx doc --build        Build docs-site/out once
    gpx doc --serve        Serve the existing build (auto-rebuild if stale)
    gpx doc --rebuild      Force a rebuild before serving

The docs are generated from docs/*.md, CONTRIBUTING.md, and the React site in
docs-site/.

WHAT IS INSIDE docs/
--------------------
index.html              Landing page
docs/.../index.html     Reference pages (getting started, spec, stdlib, CLI...)
_next/                  Compiled CSS, JavaScript, fonts, and the 3D hero
search-index.json       Offline search index used by the site search (Ctrl+K)

STATIC EXPORT NOTES
-------------------
- The site uses trailing slashes, so URLs look like /docs/language-spec/.
- All fonts are bundled locally; no CDN or internet connection is used.
- Search (Ctrl+K or /) reads search-index.json from the same server.
""", encoding="utf-8")

        print(f"[OK] Bundled offline documentation -> {docs_dest}")
        print(f"[OK] Wrote documentation guide -> {guide.name}")
        return True

    @classmethod
    def init(cls, target_dir: Path, name: Optional[str] = None, template: str = "cli", use_toml: bool = True) -> GPXProjectManifest:
        target_dir.mkdir(parents=True, exist_ok=True)
        proj_name = name or target_dir.name or "gpx_app"
        template_key = template.lower() if template.lower() in cls.TEMPLATES else "cli"

        manifest_path = target_dir / ("gpx.toml" if use_toml else "gpx.json")
        ext = ".bin" if template_key == "riscv" else (".wasm" if template_key == "web" else ".exe")
        target_arch = "riscv" if template_key == "riscv" else ("wasm" if template_key == "web" else "c")

        manifest_data = {
            "package": {
                "name": proj_name,
                "version": "0.1.0",
                "authors": ["GPX Developer"],
                "description": f"A {template_key} project powered by GPX",
                "entry": "src/main.gpx",
                "template": template_key
            },
            "dependencies": {},
            "build": {
                "target": target_arch,
                "output": f"bin/{proj_name}{ext}",
                "opt": True
            }
        }
        manifest = GPXProjectManifest(manifest_data, manifest_path)
        manifest.save()

        # Create project layout
        src_dir = target_dir / "src"
        src_dir.mkdir(exist_ok=True)
        tests_dir = target_dir / "tests"
        tests_dir.mkdir(exist_ok=True)
        bin_dir = target_dir / "bin"
        bin_dir.mkdir(exist_ok=True)

        tmpl = cls.TEMPLATES[template_key]
        main_file = src_dir / "main.gpx"
        if not main_file.exists():
            main_file.write_text(tmpl["main"], encoding="utf-8")

        test_file = tests_dir / "test_main.gpx"
        if not test_file.exists():
            test_file.write_text(tmpl["test"], encoding="utf-8")

        readme = target_dir / "README.md"
        if not readme.exists():
            readme.write_text(f"""# {proj_name}

A `{template_key}` application built with **GPX (Guided Programming eXperience)**.

## Commands

- **Build**: `gpx pkg build`
- **Run**: `gpx pkg run`
- **Test**: `gpx pkg test`
- **Docs**: `gpx doc --serve` (see `GettingStarted.txt`)
""", encoding="utf-8")

        gitignore = target_dir / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text("bin/\ngpx_modules/\n*.exe\n*.bin\n*.wasm\n", encoding="utf-8")

        cls._bundle_docs(target_dir)

        print(f"[OK] Initialized GPX {template_key} project '{proj_name}' in {target_dir.resolve()}")
        return manifest

    @classmethod
    def new(cls, project_name: str, template: str = "cli", parent_dir: Optional[Path] = None) -> Path:
        parent = parent_dir or Path.cwd()
        target_dir = parent / project_name
        if target_dir.exists() and any(target_dir.iterdir()):
            raise FileExistsError(f"Directory '{target_dir}' already exists and is not empty.")
        cls.init(target_dir, name=project_name, template=template)
        return target_dir

    @classmethod
    def add(cls, project_dir: Path, dep_name: str, path: Optional[str] = None, version: Optional[str] = None) -> None:
        manifest = GPXProjectManifest.load(project_dir)
        deps = manifest.data.setdefault("dependencies", {})
        if path:
            deps[dep_name] = {"path": path}
        else:
            deps[dep_name] = version or "latest"
        manifest.save()
        print(f"[OK] Added dependency '{dep_name}' to {manifest.path.name}")

    @classmethod
    def remove(cls, project_dir: Path, dep_name: str) -> None:
        manifest = GPXProjectManifest.load(project_dir)
        deps = manifest.data.get("dependencies", {})
        if dep_name in deps:
            del deps[dep_name]
            manifest.save()
            print(f"[OK] Removed dependency '{dep_name}' from {manifest.path.name}")
        else:
            print(f"[WARN] Dependency '{dep_name}' not found in manifest.")

    @classmethod
    def list_info(cls, project_dir: Path) -> None:
        manifest = GPXProjectManifest.load(project_dir)
        pkg = manifest.data.get("package", {})
        print("=" * 60)
        print(f"  GPX Project: {pkg.get('name', 'unknown')} (v{pkg.get('version', '0.0.0')})")
        print("=" * 60)
        print(f"  Description: {pkg.get('description', '')}")
        print(f"  Template   : {pkg.get('template', 'cli')}")
        print(f"  Entry Point: {pkg.get('entry', 'src/main.gpx')}")
        print(f"  Target Arch: {manifest.target}")
        print(f"  Output Path: {manifest.output}")
        print("-" * 60)
        deps = manifest.dependencies
        if deps:
            print(f"  Dependencies ({len(deps)}):")
            for k, v in deps.items():
                print(f"    * {k}: {v}")
        else:
            print("  Dependencies: (None)")
        print("=" * 60)

    @classmethod
    def install(cls, project_dir: Path) -> None:
        manifest = GPXProjectManifest.load(project_dir)
        deps = manifest.dependencies
        modules_dir = project_dir / "gpx_modules"
        modules_dir.mkdir(exist_ok=True)
        count = 0
        for name, spec in deps.items():
            count += 1
            if isinstance(spec, dict) and "path" in spec:
                src_path = (project_dir / spec["path"]).resolve()
                dest_path = modules_dir / name
                if src_path.exists():
                    if not dest_path.exists():
                        if sys.platform == "win32":
                            # Copy on Windows if symlink lacks privilege
                            try:
                                os.symlink(src_path, dest_path, target_is_directory=src_path.is_dir())
                            except Exception:
                                if src_path.is_dir():
                                    shutil.copytree(src_path, dest_path, dirs_exist_ok=True)
                                else:
                                    shutil.copy2(src_path, dest_path)
                        else:
                            os.symlink(src_path, dest_path)
                    print(f"  - Linked local package '{name}' -> {src_path}")
            else:
                # Simulated remote cache registry check
                cached_pkg = modules_dir / name
                cached_pkg.mkdir(exist_ok=True)
                inc_file = cached_pkg / f"{name}.gpx"
                if not inc_file.exists():
                    inc_file.write_text(f"// Auto-resolved package {name} v{spec}\n#pragma once\n", encoding="utf-8")
                print(f"  - Installed '{name}' ({spec})")
        print(f"[OK] Installed {count} package(s) into gpx_modules/")

    @classmethod
    def build(cls, project_dir: Path, release: bool = False) -> int:
        manifest = GPXProjectManifest.load(project_dir)
        entry_file = (project_dir / manifest.entry).resolve()
        if not entry_file.exists():
            print(f"[ERROR] Entry file '{manifest.entry}' not found in {project_dir.resolve()}", file=sys.stderr)
            return 1

        output_file = (project_dir / manifest.output).resolve()
        output_file.parent.mkdir(parents=True, exist_ok=True)

        include_dirs = [
            project_dir / "src",
            project_dir / "include",
            project_dir / "gpx_modules"
        ]
        # Include paths for any path dependencies
        for spec in manifest.dependencies.values():
            if isinstance(spec, dict) and "path" in spec:
                include_dirs.append((project_dir / spec["path"]).resolve())

        inc_args = []
        for inc in include_dirs:
            if inc.exists():
                inc_args.extend(["-I", str(inc)])

        build_args = [
            str(entry_file),
            "--target", manifest.target,
            "-o", str(output_file)
        ] + inc_args

        if manifest.data.get("build", {}).get("opt", True) or release:
            build_args.append("--opt")

        print(f"[*] Building {manifest.name} ({manifest.entry}) -> {manifest.output}...")
        from compiler.main import main as gpx_compiler_main
        old_argv = sys.argv
        try:
            sys.argv = ["gpx"] + build_args
            gpx_compiler_main()
            print(f"[OK] Build completed successfully: {output_file.name}")
            return 0
        except SystemExit as se:
            return se.code or 0
        except Exception as e:
            print(f"[BUILD ERROR] {e}", file=sys.stderr)
            return 1
        finally:
            sys.argv = old_argv

    @classmethod
    def run(cls, project_dir: Path, run_args: Optional[List[str]] = None) -> int:
        manifest = GPXProjectManifest.load(project_dir)
        output_file = (project_dir / manifest.output).resolve()
        if not output_file.exists():
            print(f"[*] Binary '{output_file.name}' not found. Triggering build...")
            res = cls.build(project_dir)
            if res != 0:
                return res

        import subprocess
        if manifest.target == "c" and output_file.suffix.lower() == ".exe":
            cmd = [str(output_file)] + (run_args or [])
            print(f"[*] Executing binary -> {output_file.name}")
            return subprocess.call(cmd)
        else:
            # Fallback or VM run
            entry_file = (project_dir / manifest.entry).resolve()
            include_dirs = [
                project_dir / "src",
                project_dir / "include",
                project_dir / "gpx_modules"
            ]
            inc_args = []
            for inc in include_dirs:
                if inc.exists():
                    inc_args.extend(["-I", str(inc)])

            print(f"[*] Executing in VM -> {manifest.entry}")
            from compiler.main import main as gpx_compiler_main
            old_argv = sys.argv
            try:
                sys.argv = ["gpx", str(entry_file), "--run"] + inc_args
                gpx_compiler_main()
                return 0
            except SystemExit as se:
                return se.code or 0
            finally:
                sys.argv = old_argv

    @classmethod
    def test(cls, project_dir: Path) -> int:
        tests_dir = project_dir / "tests"
        if not tests_dir.exists():
            print(f"[WARN] No tests/ directory found in {project_dir.resolve()}")
            return 0

        test_files = list(tests_dir.glob("*.gpx"))
        if not test_files:
            print("[WARN] No .gpx test files found in tests/")
            return 0

        print(f"[*] Running {len(test_files)} test suite(s)...")
        include_dirs = [
            project_dir / "src",
            project_dir / "include",
            project_dir / "gpx_modules"
        ]
        inc_args = []
        for inc in include_dirs:
            if inc.exists():
                inc_args.extend(["-I", str(inc)])

        passed = 0
        failed = 0
        from compiler.main import main as gpx_compiler_main

        for tf in test_files:
            print(f"  -> Testing {tf.name}...")
            old_argv = sys.argv
            try:
                sys.argv = ["gpx", str(tf), "--run"] + inc_args
                gpx_compiler_main()
                passed += 1
            except SystemExit as se:
                if se.code == 0:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"     FAILED: {e}")
                failed += 1
            finally:
                sys.argv = old_argv

        print("=" * 40)
        print(f"Test Results: {passed} passed, {failed} failed")
        print("=" * 40)
        return 0 if failed == 0 else 1

    @classmethod
    def pack(cls, project_dir: Path, output_tar: Optional[Path] = None) -> Path:
        manifest = GPXProjectManifest.load(project_dir)
        pkg_name = manifest.name
        pkg_ver = manifest.version
        out_file = output_tar or (project_dir / f"{pkg_name}-{pkg_ver}.gpxpkg")

        # Exclude patterns
        exclude_dirs = {"bin", ".git", "__pycache__", "gpx_modules"}

        with tarfile.open(out_file, "w:gz") as tar:
            for item in project_dir.iterdir():
                if item.name in exclude_dirs or item == out_file or item.suffix in (".exe", ".bin"):
                    continue
                tar.add(item, arcname=f"{pkg_name}/{item.name}")

        print(f"[OK] Packaged project into offline bundle -> {out_file.resolve()}")
        return out_file
