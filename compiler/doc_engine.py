"""
GPX Offline Documentation Engine & Interactive Browser (compiler/doc_engine.py)
Generates complete standalone offline HTML/CSS/JS documentation and provides CLI symbol search.
"""

from __future__ import annotations
import os
import sys
import json
import webbrowser
import http.server
import socketserver
from pathlib import Path
from typing import Dict, Any, List, Optional


DOC_CATALOG: Dict[str, Any] = {
    "libraries": {
        "<io.gpx>": {
            "title": "Standard Input / Output Operations",
            "description": "C-compatible stream file operations and high-level string reading and writing.",
            "functions": [
                {"name": "read_file", "sig": "fn read_file(path: string) -> string", "desc": "Reads an entire file and returns its content as a UTF-8 string."},
                {"name": "write_file", "sig": "fn write_file(path: string, content: string) -> int", "desc": "Writes string content to a file. Overwrites if file exists. Returns bytes written or error."},
                {"name": "append_file", "sig": "fn append_file(path: string, content: string) -> int", "desc": "Appends string content to the end of a file."},
                {"name": "file_exists", "sig": "fn file_exists(path: string) -> int", "desc": "Returns 1 if the file exists at path, 0 otherwise."},
                {"name": "file_remove", "sig": "fn file_remove(path: string) -> int", "desc": "Deletes the file at the given path. Returns 0 on success, -1 on failure."},
                {"name": "fopen", "sig": "fn fopen(filename: string, mode: string) -> *void", "desc": "Opens a file stream in specified mode ('r', 'w', 'a', 'rb', 'wb'). Returns stream pointer or null."},
                {"name": "fclose", "sig": "fn fclose(stream: *void) -> int", "desc": "Closes an open file stream. Returns 0 on success."},
                {"name": "fseek", "sig": "fn fseek(stream: *void, offset: int, whence: int) -> int", "desc": "Sets stream position offset relative to SEEK_SET (0), SEEK_CUR (1), or SEEK_END (2)."},
                {"name": "ftell", "sig": "fn ftell(stream: *void) -> int", "desc": "Returns the current byte position within the stream."}
            ]
        },
        "<fs.gpx>": {
            "title": "File System & OOP File Operations",
            "description": "High-level file system metadata helpers and OOP File struct implementing IFile interface.",
            "interfaces": [
                {
                    "name": "IFile",
                    "desc": "Standard contract for file system entity access.",
                    "methods": ["exists(self: *Self) -> int", "size(self: *Self) -> int", "read(self: *Self) -> string", "write(self: *Self, content: string) -> int"]
                }
            ],
            "structs": [
                {
                    "name": "File",
                    "desc": "OOP File handle wrapper implementing IFile.",
                    "fields": ["pub path: string"],
                    "methods": [
                        "exists(self: *File) -> int",
                        "size(self: *File) -> int",
                        "read(self: *File) -> string",
                        "write(self: *File, content: string) -> int",
                        "append(self: *File, content: string) -> int",
                        "delete(self: *File) -> int",
                        "copy_to(self: *File, dest: string) -> int"
                    ],
                    "constructor": "File_new(path: string) -> File"
                }
            ],
            "functions": [
                {"name": "fs_exists", "sig": "fn fs_exists(path: string) -> int", "desc": "Returns 1 if file exists, 0 otherwise."},
                {"name": "fs_file_size", "sig": "fn fs_file_size(path: string) -> int", "desc": "Returns file size in bytes, or -1 if unreadable."},
                {"name": "fs_remove", "sig": "fn fs_remove(path: string) -> int", "desc": "Removes a file from the file system."},
                {"name": "fs_copy", "sig": "fn fs_copy(src: string, dest: string) -> int", "desc": "Copies a file from src to dest path."},
                {"name": "fs_read_text", "sig": "fn fs_read_text(path: string) -> string", "desc": "Reads complete UTF-8 file contents into a string."},
                {"name": "fs_write_text", "sig": "fn fs_write_text(path: string, content: string) -> int", "desc": "Writes text string to file."},
                {"name": "fs_is_empty", "sig": "fn fs_is_empty(path: string) -> int", "desc": "Returns 1 if file size is 0 bytes, 0 if non-empty, -1 if missing."}
            ]
        },
        "<datetime.gpx>": {
            "title": "Date and Time Utilities",
            "description": "Wall-clock date calculations, ISO-8601 formatting, leap-year checks, and timestamp manipulation.",
            "structs": [
                {
                    "name": "DateTime",
                    "desc": "Calendar date and 24-hour time representation.",
                    "fields": ["pub year: int", "pub month: int", "pub day: int", "pub hour: int", "pub minute: int", "pub second: int", "pub timestamp: int"],
                    "methods": [
                        "is_leap_year(self: DateTime) -> bool",
                        "days_in_month(self: DateTime) -> int",
                        "diff_seconds(self: DateTime, other: DateTime) -> int",
                        "format(self: DateTime) -> string"
                    ],
                    "constructor": "DateTime::now() -> DateTime | DateTime::from_timestamp(ts: int) -> DateTime | DateTime_from_ymd(y, m, d, h, m, s) -> DateTime"
                }
            ]
        },
        "<json.gpx>": {
            "title": "JSON Tree & Recursive Descent Parser",
            "description": "Full JSON AST tree representation, parser, and string serializer supporting objects, arrays, and primitives.",
            "structs": [
                {
                    "name": "JsonNode",
                    "desc": "Node in a JSON syntax tree (JSON_NULL, JSON_BOOL, JSON_INT, JSON_STRING, JSON_ARRAY, JSON_OBJECT).",
                    "fields": ["pub node_type: int", "pub bool_val: bool", "pub int_val: int", "pub str_val: string"],
                    "methods": [
                        "add_property(self: *JsonNode, key: string, val: *JsonNode)",
                        "get_property(self: *JsonNode, key: string) -> *JsonNode",
                        "get_string(self: *JsonNode, key: string) -> string",
                        "get_int(self: *JsonNode, key: string) -> int",
                        "get_bool(self: *JsonNode, key: string) -> bool",
                        "add_element(self: *JsonNode, elem: *JsonNode)",
                        "to_string(self: *JsonNode) -> string"
                    ],
                    "constructor": "JsonNode::new_null() | JsonNode::new_bool(v) | JsonNode::new_int(v) | JsonNode::new_string(s) | JsonNode::new_array() | JsonNode::new_object()"
                }
            ],
            "functions": [
                {"name": "json_parse", "sig": "fn json_parse(json_str: string) -> *JsonNode", "desc": "Parses a JSON string into a root JsonNode pointer. Returns null on syntax error."}
            ]
        },
        "<string.gpx>": {
            "title": "String Manipulation & Slicing",
            "description": "High-performance string length, substring, concatenation, casing, search, and character inspection.",
            "functions": [
                {"name": "strlen", "sig": "fn strlen(s: string) -> int", "desc": "Returns the number of characters in the string."},
                {"name": "substr", "sig": "fn substr(s: string, start: int, len: int) -> string", "desc": "Extracts substring of length len beginning at start index."},
                {"name": "str_char_at", "sig": "fn str_char_at(s: string, index: int) -> char", "desc": "Returns character code at the specified 0-based index."},
                {"name": "str_contains", "sig": "fn str_contains(haystack: string, needle: string) -> bool", "desc": "Returns true if needle is found inside haystack."},
                {"name": "str_to_upper", "sig": "fn str_to_upper(s: string) -> string", "desc": "Converts string to uppercase."},
                {"name": "str_to_lower", "sig": "fn str_to_lower(s: string) -> string", "desc": "Converts string to lowercase."},
                {"name": "str_trim", "sig": "fn str_trim(s: string) -> string", "desc": "Trims leading and trailing whitespace."}
            ]
        },
        "<math.gpx>": {
            "title": "Mathematical Functions & Constants",
            "description": "Standard numerical methods, trigonometry, logarithmic operations, and constants.",
            "functions": [
                {"name": "sqrt", "sig": "fn sqrt(x: double) -> double", "desc": "Computes square root."},
                {"name": "pow", "sig": "fn pow(base: double, exp: double) -> double", "desc": "Computes base raised to the power of exp."},
                {"name": "abs", "sig": "fn abs(x: int) -> int", "desc": "Computes integer absolute value."},
                {"name": "sin", "sig": "fn sin(rad: double) -> double", "desc": "Computes sine of angle in radians."},
                {"name": "cos", "sig": "fn cos(rad: double) -> double", "desc": "Computes cosine of angle in radians."},
                {"name": "min", "sig": "fn min(a: double, b: double) -> double", "desc": "Returns the lesser of two values."},
                {"name": "max", "sig": "fn max(a: double, b: double) -> double", "desc": "Returns the greater of two values."}
            ]
        },
        "<memory.gpx>": {
            "title": "Dynamic Heap Memory Management",
            "description": "Direct memory allocation, deallocation, copying, and block inspection.",
            "functions": [
                {"name": "malloc", "sig": "fn malloc(bytes: int) -> *void", "desc": "Allocates bytes on heap memory and returns untyped pointer."},
                {"name": "free", "sig": "fn free(ptr: *void)", "desc": "Deallocates heap memory block."},
                {"name": "memcpy", "sig": "fn memcpy(dest: *void, src: *void, count: int) -> *void", "desc": "Copies count bytes from src to dest buffer."},
                {"name": "memset", "sig": "fn memset(dest: *void, value: int, count: int) -> *void", "desc": "Fills count bytes of memory with value byte."}
            ]
        },
        "<path.gpx>": {
            "title": "File Path Utilities",
            "description": "Cross-platform path joining, basename, dirname, and extension extraction.",
            "functions": [
                {"name": "path_join", "sig": "fn path_join(dir: string, file: string) -> string", "desc": "Joins two path segments with normalized separators."},
                {"name": "path_basename", "sig": "fn path_basename(path: string) -> string", "desc": "Returns file name component of a path."},
                {"name": "path_dirname", "sig": "fn path_dirname(path: string) -> string", "desc": "Returns directory path component."},
                {"name": "path_extension", "sig": "fn path_extension(path: string) -> string", "desc": "Returns file extension including leading dot (e.g. '.gpx')."}
            ]
        },
        "<test.gpx>": {
            "title": "Unit Testing & Assertions",
            "description": "Lightweight built-in testing framework with colored status reports and counter summaries.",
            "functions": [
                {"name": "test_assert", "sig": "fn test_assert(cond: bool, test_name: string)", "desc": "Asserts that cond is true. Prints [PASS] or [FAIL]."},
                {"name": "test_assert_eq", "sig": "fn test_assert_eq(actual: int, expected: int, test_name: string)", "desc": "Asserts equality between two integers."},
                {"name": "test_summary", "sig": "fn test_summary()", "desc": "Outputs total test summary tally."}
            ]
        },
        "<vega/bsp.gpx>": {
            "title": "VEGA RISC-V Bare-Metal Hardware Abstraction",
            "description": "Board Support Package for CDAC THEJAS32 / VEGA processors: UART, GPIO, timers, interrupts, and PWM.",
            "functions": [
                {"name": "UART0_init", "sig": "fn UART0_init(baudrate: int)", "desc": "Initializes serial UART0 with the given baud rate."},
                {"name": "GPIO_set_pin_mode", "sig": "fn GPIO_set_pin_mode(pin: int, mode: int)", "desc": "Sets GPIO direction (0: Input, 1: Output)."},
                {"name": "GPIO_write_pin", "sig": "fn GPIO_write_pin(pin: int, state: int)", "desc": "Writes digital HIGH (1) or LOW (0) to GPIO pin."},
                {"name": "GPIO_read_pin", "sig": "fn GPIO_read_pin(pin: int) -> int", "desc": "Reads current digital state of GPIO pin."},
                {"name": "udelay", "sig": "fn udelay(microseconds: int)", "desc": "Hardware busy-wait delay using mcycle counter."}
            ]
        }
    },
    "guides": {
        "oop": {
            "title": "Object-Oriented Programming (OOP) in GPX",
            "content": """GPX provides modern, type-safe OOP capabilities:

1. Access Modifiers:
   - 'pub': Public access from external callers and modules.
   - 'priv': Private access restricted exclusively to the struct's own methods.

2. Interfaces & Contracts:
   Define interfaces using 'interface Name { fn method(self: *Self) -> Ret; }'.
   Implement with 'struct Type implements Name { ... }'. The compiler enforces
   that all required methods and signatures are satisfied.

3. Receiver Methods:
   Declare receiver methods with 'fn (self: *Type) method_name()'.
   Enables natural dot syntax: 'obj.method_name()'.

4. Operator Overloading:
   Overload +, -, *, /, %, ==, !=, <, <=, >, >= directly:
   'fn (self: Vector) + (other: Vector) -> Vector'
   Desugars automatically into fast direct function calls across all targets."""
        },
        "tooling": {
            "title": "Developer Tooling & Package Management",
            "content": """GPX ships with a batteries-included developer suite:

- 'gpx <file.gpx> --run': Instant VM execution without GCC.
- 'gpx <file.gpx> -o app.exe': Compiles optimized native binary.
- 'gpx pkg init / new': Initializes project layout with gpx.toml.
- 'gpx pkg build / run / test': Automated package building and test discovery.
- 'gpx fmt <file.gpx>': Canonical code formatting.
- 'gpx lint <file.gpx>': Static code analysis and diagnostics.
- 'gpx doc --serve': Starts local offline documentation server.
- 'gpx doc <symbol>': Interactive terminal documentation search."""
        }
    }
}


class GPXDocEngine:
    """Offline documentation renderer, terminal search engine, and local server."""

    @classmethod
    def search_terminal(cls, query: Optional[str] = None) -> None:
        if not query:
            print("=" * 68)
            print("  GPX Standard Libraries & Offline Documentation Index")
            print("=" * 68)
            for lib_name, lib_data in DOC_CATALOG["libraries"].items():
                print(f"  {lib_name:<18} - {lib_data['title']}")
            print("-" * 68)
            print("  Guides:")
            for g_key, g_data in DOC_CATALOG["guides"].items():
                print(f"  guide:{g_key:<12} - {g_data['title']}")
            print("=" * 68)
            print("  Usage: gpx doc <symbol_or_header> | gpx doc --serve | gpx doc --build")
            return

        q = query.lower().strip()
        matches = []

        # Check guides
        if q in DOC_CATALOG["guides"]:
            g = DOC_CATALOG["guides"][q]
            print("=" * 68)
            print(f"  GUIDE: {g['title']}")
            print("=" * 68)
            print(g["content"])
            print("=" * 68)
            return

        # Check library exact match
        for lib_name, lib_data in DOC_CATALOG["libraries"].items():
            if q in lib_name.lower():
                print("=" * 68)
                print(f"  HEADER: {lib_name} - {lib_data['title']}")
                print("=" * 68)
                print(f"  {lib_data['description']}\n")
                if "structs" in lib_data:
                    print("  [Structs]:")
                    for st in lib_data["structs"]:
                        print(f"    struct {st['name']} ({st.get('desc', '')})")
                        for m in st.get("methods", []):
                            print(f"      . {m}")
                if "functions" in lib_data:
                    print("  [Functions]:")
                    for fn in lib_data["functions"]:
                        print(f"    - {fn['sig']}")
                        print(f"        {fn['desc']}")
                print("=" * 68)
                return

        # Check functions / structs match
        for lib_name, lib_data in DOC_CATALOG["libraries"].items():
            for fn in lib_data.get("functions", []):
                if q in fn["name"].lower():
                    matches.append((lib_name, "Function", fn["name"], fn["sig"], fn["desc"]))
            for st in lib_data.get("structs", []):
                if q in st["name"].lower():
                    matches.append((lib_name, "Struct", st["name"], f"struct {st['name']}", st["desc"]))

        if matches:
            print("=" * 68)
            print(f"  GPX Documentation Results for '{query}' ({len(matches)} match(es))")
            print("=" * 68)
            for lib, kind, name, sig, desc in matches:
                print(f"  [{kind}] {name} (from {lib})")
                print(f"    Signature: {sig}")
                print(f"    Summary  : {desc}\n")
            print("=" * 68)
        else:
            print(f"[!] No documentation matches found for '{query}'. Try 'gpx doc' for full index.")

    @classmethod
    def generate_html_bundle(cls, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        catalog_json = json.dumps(DOC_CATALOG, indent=2)

        template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GPX Language Reference & Offline Documentation</title>
    <style>
        :root {
            --bg-color: #0b0f19;
            --surface-color: #151d2e;
            --surface-hover: #1f2b42;
            --surface-active: #25334d;
            --border-color: #27354f;
            --primary-color: #38bdf8;
            --primary-hover: #0ea5e9;
            --text-color: #f1f5f9;
            --text-muted: #94a3b8;
            --code-bg: #070a12;
            --accent-green: #10b981;
            --accent-purple: #a855f7;
            --accent-amber: #f59e0b;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: var(--bg-color);
            color: var(--text-color);
            display: flex;
            height: 100vh;
            overflow: hidden;
        }
        #sidebar {
            width: 330px;
            min-width: 330px;
            background: var(--surface-color);
            border-right: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            user-select: none;
        }
        .sidebar-header {
            padding: 20px 24px;
            border-bottom: 1px solid var(--border-color);
            background: rgba(11, 15, 25, 0.4);
        }
        .sidebar-header h1 {
            font-size: 1.25rem;
            color: var(--primary-color);
            display: flex;
            align-items: center;
            gap: 10px;
            font-weight: 700;
            letter-spacing: -0.02em;
        }
        .sidebar-header .version-tag {
            font-size: 0.75rem;
            color: var(--text-muted);
            margin-top: 4px;
            display: block;
        }
        .search-box {
            padding: 14px 20px;
            border-bottom: 1px solid var(--border-color);
        }
        .search-box input {
            width: 100%;
            padding: 10px 14px;
            background: var(--code-bg);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            color: var(--text-color);
            font-size: 0.9rem;
            outline: none;
            transition: all 0.2s ease;
        }
        .search-box input:focus {
            border-color: var(--primary-color);
            box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.15);
        }
        .nav-list {
            overflow-y: auto;
            flex: 1;
            padding: 14px 16px;
        }
        .nav-section {
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--text-muted);
            text-transform: uppercase;
            padding: 10px 10px 6px;
            letter-spacing: 0.08em;
        }
        .nav-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 9px 14px;
            border-radius: 6px;
            color: var(--text-color);
            font-size: 0.88rem;
            cursor: pointer;
            transition: all 0.15s ease;
            margin-bottom: 2px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        }
        .nav-item:hover {
            background: var(--surface-hover);
            color: var(--primary-color);
        }
        .nav-item.active {
            background: var(--surface-active);
            color: var(--primary-color);
            font-weight: 600;
            border-left: 3px solid var(--primary-color);
        }
        #main {
            flex: 1;
            overflow-y: auto;
            padding: 40px 60px;
        }
        .doc-header {
            margin-bottom: 32px;
            padding-bottom: 24px;
            border-bottom: 1px solid var(--border-color);
        }
        .doc-header h2 {
            font-size: 2.2rem;
            color: var(--text-color);
            margin-bottom: 10px;
            letter-spacing: -0.02em;
        }
        .doc-header p {
            color: var(--text-muted);
            font-size: 1.1rem;
            line-height: 1.6;
        }
        .section-title {
            margin: 30px 0 16px;
            font-size: 1.25rem;
            color: var(--text-color);
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .card {
            background: var(--surface-color);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 22px;
            margin-bottom: 20px;
            position: relative;
            transition: border-color 0.15s ease;
        }
        .card:hover {
            border-color: #3b4d70;
        }
        .card-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 12px;
        }
        .card-title {
            color: var(--primary-color);
            font-size: 1.1rem;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-weight: 600;
        }
        .card-desc {
            color: var(--text-muted);
            line-height: 1.6;
            margin-bottom: 14px;
            font-size: 0.95rem;
        }
        .code-container {
            position: relative;
        }
        pre {
            background: var(--code-bg);
            padding: 16px 20px;
            border-radius: 8px;
            overflow-x: auto;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 0.88rem;
            line-height: 1.5;
            border: 1px solid #1a2333;
            color: #7dd3fc;
        }
        .badge {
            display: inline-block;
            padding: 3px 10px;
            font-size: 0.72rem;
            border-radius: 20px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .badge-lib { background: rgba(56, 189, 248, 0.15); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.3); }
        .badge-interface { background: rgba(168, 85, 247, 0.15); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.3); }
        .badge-struct { background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }
        .badge-guide { background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }
        .copy-btn {
            position: absolute;
            top: 10px;
            right: 10px;
            background: var(--surface-color);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.75rem;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .copy-btn:hover {
            color: var(--text-color);
            border-color: var(--primary-color);
        }
        .copy-btn.copied {
            color: var(--accent-green);
            border-color: var(--accent-green);
        }
    </style>
</head>
<body>
    <div id="sidebar">
        <div class="sidebar-header">
            <h1>⚡ GPX Docs</h1>
            <span class="version-tag">Official Offline Documentation Portal v0.9.1</span>
        </div>
        <div class="search-box">
            <input type="text" id="searchInput" placeholder="Search functions, structs, headers..." autocomplete="off">
        </div>
        <div class="nav-list" id="navList">
            <!-- Dynamically populated -->
        </div>
    </div>
    <div id="main">
        <div id="content">
            <!-- Dynamically rendered -->
        </div>
    </div>

    <!-- Embedded Catalog Data -->
    <script type="application/json" id="catalog-data">
__CATALOG_JSON__
    </script>

    <script>
        const catalog = JSON.parse(document.getElementById("catalog-data").textContent);
        let currentTarget = "<io.gpx>";
        let currentType = "lib";

        function escapeHtml(str) {
            if (str === undefined || str === null) return "";
            return String(str)
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;")
                .replace(/'/g, "&#39;");
        }

        function copyCode(btn, codeText) {
            navigator.clipboard.writeText(codeText).then(() => {
                const orig = btn.innerText;
                btn.innerText = "Copied!";
                btn.classList.add("copied");
                setTimeout(() => {
                    btn.innerText = orig;
                    btn.classList.remove("copied");
                }, 1500);
            });
        }

        function renderNav() {
            const nav = document.getElementById("navList");
            let html = '<div class="nav-section">Standard Libraries</div>';

            for (const lib of Object.keys(catalog.libraries)) {
                const isActive = (currentType === "lib" && currentTarget === lib);
                html += `
                    <div class="nav-item ${isActive ? 'active' : ''}" data-type="lib" data-target="${escapeHtml(lib)}">
                        <span>${escapeHtml(lib)}</span>
                    </div>
                `;
            }

            html += '<div class="nav-section" style="margin-top: 20px;">Language Guides</div>';
            for (const g of Object.keys(catalog.guides)) {
                const guide = catalog.guides[g];
                const isActive = (currentType === "guide" && currentTarget === g);
                html += `
                    <div class="nav-item ${isActive ? 'active' : ''}" data-type="guide" data-target="${escapeHtml(g)}">
                        <span>${escapeHtml(guide.title)}</span>
                    </div>
                `;
            }

            nav.innerHTML = html;
        }

        function renderLib(libKey) {
            currentTarget = libKey;
            currentType = "lib";
            renderNav();

            const lib = catalog.libraries[libKey];
            if (!lib) return;

            let out = `
                <div class="doc-header">
                    <h2><span style="color: var(--primary-color)">${escapeHtml(libKey)}</span></h2>
                    <p>${escapeHtml(lib.description)}</p>
                </div>
            `;

            // Interfaces
            if (lib.interfaces && lib.interfaces.length > 0) {
                out += `<div class="section-title">Interfaces</div>`;
                for (const iface of lib.interfaces) {
                    const ifaceCode = `interface ${iface.name} {\\n  ${iface.methods.join('\\n  ')}\\n}`;
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title">${escapeHtml(iface.name)}</span>
                                <span class="badge badge-interface">Interface</span>
                            </div>
                            <div class="card-desc">${escapeHtml(iface.desc)}</div>
                            <div class="code-container">
                                <button class="copy-btn" onclick="copyCode(this, ${JSON.stringify(ifaceCode)})">Copy</button>
                                <pre>${escapeHtml(ifaceCode)}</pre>
                            </div>
                        </div>
                    `;
                }
            }

            // Structs
            if (lib.structs && lib.structs.length > 0) {
                out += `<div class="section-title">Structs & OOP Types</div>`;
                for (const st of lib.structs) {
                    const methodsStr = st.methods ? st.methods.map(m => 'fn ' + m).join('\\n') : '';
                    const stCode = `struct ${st.name} {\\n  ${st.fields ? st.fields.join('\\n  ') : ''}\\n}\\n\\n// Receiver Methods:\\n${methodsStr}`;
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title">struct ${escapeHtml(st.name)}</span>
                                <span class="badge badge-struct">Struct</span>
                            </div>
                            <div class="card-desc">${escapeHtml(st.desc)}</div>
                            ${st.constructor ? `<div style="margin-bottom: 12px; font-size: 0.9rem;"><strong>Constructor:</strong> <code style="color: #38bdf8;">${escapeHtml(st.constructor)}</code></div>` : ''}
                            <div class="code-container">
                                <button class="copy-btn" onclick="copyCode(this, ${JSON.stringify(stCode)})">Copy</button>
                                <pre>${escapeHtml(stCode)}</pre>
                            </div>
                        </div>
                    `;
                }
            }

            // Functions
            if (lib.functions && lib.functions.length > 0) {
                out += `<div class="section-title">Functions</div>`;
                for (const fn of lib.functions) {
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title">${escapeHtml(fn.name)}</span>
                                <span class="badge badge-lib">${escapeHtml(libKey)}</span>
                            </div>
                            <div class="card-desc">${escapeHtml(fn.desc)}</div>
                            <div class="code-container">
                                <button class="copy-btn" onclick="copyCode(this, ${JSON.stringify(fn.sig)})">Copy</button>
                                <pre>${escapeHtml(fn.sig)}</pre>
                            </div>
                        </div>
                    `;
                }
            }

            document.getElementById("content").innerHTML = out;
            document.getElementById("main").scrollTop = 0;
        }

        function renderGuide(gKey) {
            currentTarget = gKey;
            currentType = "guide";
            renderNav();

            const g = catalog.guides[gKey];
            if (!g) return;

            const out = `
                <div class="doc-header">
                    <h2>${escapeHtml(g.title)}</h2>
                    <span class="badge badge-guide">Language Guide</span>
                </div>
                <div class="card">
                    <pre style="white-space: pre-wrap; line-height: 1.7; color: var(--text-color); font-size: 0.95rem;">${escapeHtml(g.content)}</pre>
                </div>
            `;
            document.getElementById("content").innerHTML = out;
            document.getElementById("main").scrollTop = 0;
        }

        function handleSearch(query) {
            const q = query.toLowerCase().trim();
            if (!q) {
                if (currentType === "lib") {
                    renderLib(currentTarget);
                } else {
                    renderGuide(currentTarget);
                }
                return;
            }

            let out = `
                <div class="doc-header">
                    <h2>Search Results for <span style="color: var(--primary-color)">"${escapeHtml(query)}"</span></h2>
                    <p>API matches across all standard libraries and guides</p>
                </div>
            `;
            let count = 0;

            for (const [libKey, lib] of Object.entries(catalog.libraries)) {
                for (const fn of (lib.functions || [])) {
                    if (fn.name.toLowerCase().includes(q) || fn.desc.toLowerCase().includes(q)) {
                        count++;
                        out += `
                            <div class="card">
                                <div class="card-header">
                                    <span class="card-title">${escapeHtml(fn.name)}</span>
                                    <span class="badge badge-lib">${escapeHtml(libKey)}</span>
                                </div>
                                <div class="card-desc">${escapeHtml(fn.desc)}</div>
                                <div class="code-container">
                                    <button class="copy-btn" onclick="copyCode(this, ${JSON.stringify(fn.sig)})">Copy</button>
                                    <pre>${escapeHtml(fn.sig)}</pre>
                                </div>
                            </div>
                        `;
                    }
                }
                for (const st of (lib.structs || [])) {
                    if (st.name.toLowerCase().includes(q) || (st.desc && st.desc.toLowerCase().includes(q))) {
                        count++;
                        out += `
                            <div class="card">
                                <div class="card-header">
                                    <span class="card-title">struct ${escapeHtml(st.name)}</span>
                                    <span class="badge badge-struct">${escapeHtml(libKey)}</span>
                                </div>
                                <div class="card-desc">${escapeHtml(st.desc)}</div>
                            </div>
                        `;
                    }
                }
            }

            if (count === 0) {
                out += `
                    <div class="card">
                        <div class="card-desc">No matching symbols or libraries found for "${escapeHtml(query)}".</div>
                    </div>
                `;
            }

            document.getElementById("content").innerHTML = out;
            document.getElementById("main").scrollTop = 0;
        }

        // Setup Event Listeners
        document.getElementById("navList").addEventListener("click", (e) => {
            const item = e.target.closest(".nav-item");
            if (!item) return;
            const type = item.getAttribute("data-type");
            const target = item.getAttribute("data-target");
            if (type === "lib") {
                renderLib(target);
            } else if (type === "guide") {
                renderGuide(target);
            }
        });

        document.getElementById("searchInput").addEventListener("input", (e) => {
            handleSearch(e.target.value);
        });

        window.onload = () => {
            renderNav();
            renderLib("<io.gpx>");
        };
    </script>
</body>
</html>
"""
        index_html = template.replace("__CATALOG_JSON__", catalog_json)
        index_file = output_dir / "index.html"
        index_file.write_text(index_html, encoding="utf-8")
        print(f"[OK] Generated offline documentation portal -> {index_file.resolve()}")
        return index_file

    @classmethod
    def serve(cls, docs_dir: Path, port: int = 8080) -> None:
        index_file = docs_dir / "index.html"
        if not index_file.exists():
            cls.generate_html_bundle(docs_dir)

        class QuietHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(docs_dir), **kwargs)
            def log_message(self, format, *args):
                pass  # Silence terminal spam

        url = f"http://localhost:{port}/index.html"
        print("=" * 68)
        print(f"  ⚡ GPX Offline Documentation Server running at: {url}")
        print("  Press Ctrl+C to stop the server.")
        print("=" * 68)

        try:
            webbrowser.open(url)
        except Exception:
            pass

        try:
            with socketserver.TCPServer(("", port), QuietHandler) as httpd:
                httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[OK] GPX Documentation Server stopped.")
        except Exception as e:
            print(f"[ERROR] Could not start server on port {port}: {e}", file=sys.stderr)
