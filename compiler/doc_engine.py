"""
GPX Offline Documentation Engine & Interactive Portal (compiler/doc_engine.py)
Generates a complete, zero-dependency, interactive offline HTML/CSS/JS
documentation hub and provides fast terminal symbol search (`gpx doc`).
"""

from __future__ import annotations
import sys
import json
import os
import shutil
import subprocess
import webbrowser
import http.server
import socketserver
from pathlib import Path
from typing import Dict, Any, Optional


DOC_CATALOG: Dict[str, Any] = {
    "version": "0.9.1",
    "libraries": {
        "<io.gpx>": {
            "category": "Core & System",
            "title": "Standard Input / Output Operations",
            "description": "C-compatible stream file operations and high-level UTF-8 file reading, writing, and removal helpers.",
            "example": '#include <io.gpx>\n\nfn main() -> int {\n    write_file("notes.txt", "Hello from GPX IO!");\n    if file_exists("notes.txt") == 1 {\n        let text = read_file("notes.txt");\n        print("Read:", text);\n        file_remove("notes.txt");\n    }\n    return 0;\n}',
            "functions": [
                {"name": "read_file", "sig": "fn read_file(path: string) -> string", "desc": "Reads an entire file and returns its contents as a UTF-8 string."},
                {"name": "write_file", "sig": "fn write_file(path: string, content: string) -> int", "desc": "Writes string content to a file (overwrites existing file). Returns 1 on success, 0 on error."},
                {"name": "append_file", "sig": "fn append_file(path: string, content: string) -> int", "desc": "Appends string content to the end of an existing or new file."},
                {"name": "file_exists", "sig": "fn file_exists(path: string) -> int", "desc": "Returns 1 if a file exists at the specified path, or 0 otherwise."},
                {"name": "file_remove", "sig": "fn file_remove(path: string) -> int", "desc": "Deletes the file at path. Returns 0 on success or -1 on failure."},
                {"name": "fopen", "sig": "fn fopen(filename: string, mode: string) -> *void", "desc": "Opens a file stream in mode ('r', 'w', 'a', 'rb', 'wb'). Returns stream pointer or null."},
                {"name": "fclose", "sig": "fn fclose(stream: *void) -> int", "desc": "Flushes and closes an open file stream. Returns 0 on success."},
                {"name": "fread", "sig": "fn fread(ptr: *void, size: int, count: int, stream: *void) -> int", "desc": "Reads count items of size bytes from stream into buffer ptr."},
                {"name": "fwrite", "sig": "fn fwrite(ptr: *void, size: int, count: int, stream: *void) -> int", "desc": "Writes count items of size bytes from buffer ptr to stream."},
                {"name": "fseek", "sig": "fn fseek(stream: *void, offset: int, whence: int) -> int", "desc": "Moves stream cursor relative to SEEK_SET (0), SEEK_CUR (1), or SEEK_END (2)."},
                {"name": "ftell", "sig": "fn ftell(stream: *void) -> int", "desc": "Returns the current byte offset of the stream cursor."}
            ]
        },
        "<fs.gpx>": {
            "category": "Core & System",
            "title": "File System & OOP File Wrapper",
            "description": "High-level file metadata helpers, safe file copying, and OOP File struct implementing the IFile interface.",
            "example": '#include <fs.gpx>\n\nfn main() -> int {\n    fs_write_text("demo.txt", "GPX File System");\n    print("Size:", fs_file_size("demo.txt"), "bytes");\n    let content = fs_read_text("demo.txt");\n    print(content);\n    fs_remove("demo.txt");\n    return 0;\n}',
            "interfaces": [
                {
                    "name": "IFile",
                    "desc": "Standard contract for object-oriented file handle implementations.",
                    "methods": [
                        "fn exists(self: *Self) -> int;",
                        "fn size(self: *Self) -> int;",
                        "fn read(self: *Self) -> string;",
                        "fn write(self: *Self, content: string) -> int;"
                    ]
                }
            ],
            "structs": [
                {
                    "name": "File",
                    "desc": "OOP File wrapper struct implementing IFile.",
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
                    "constructor": "File { path: \"notes.txt\" }"
                }
            ],
            "functions": [
                {"name": "fs_exists", "sig": "fn fs_exists(path: string) -> int", "desc": "Returns 1 if file exists at path, 0 otherwise."},
                {"name": "fs_file_size", "sig": "fn fs_file_size(path: string) -> int", "desc": "Returns exact byte size of file, or -1 if unreadable."},
                {"name": "fs_read_text", "sig": "fn fs_read_text(path: string) -> string", "desc": "Reads complete UTF-8 file contents into a string."},
                {"name": "fs_write_text", "sig": "fn fs_write_text(path: string, content: string) -> int", "desc": "Writes text string to path."},
                {"name": "fs_append_text", "sig": "fn fs_append_text(path: string, content: string) -> int", "desc": "Appends text string to end of file."},
                {"name": "fs_copy", "sig": "fn fs_copy(src: string, dest: string) -> int", "desc": "Copies contents from src to dest. Returns 0 on success."},
                {"name": "fs_remove", "sig": "fn fs_remove(path: string) -> int", "desc": "Deletes file at path. Returns 0 on success."},
                {"name": "fs_is_empty", "sig": "fn fs_is_empty(path: string) -> int", "desc": "Returns 1 if size is 0 bytes, 0 if non-empty, -1 if missing."}
            ]
        },
        "<string.gpx>": {
            "category": "Core & System",
            "title": "String Manipulation & Conversions",
            "description": "String inspection, slicing, search predicates, case conversion, trimming, and integer/char conversions.",
            "example": '#include <string.gpx>\n\nfn main() -> int {\n    let raw = "  Hello, GPX!  ";\n    let clean = str_trim(raw);\n    print("Upper:", str_to_upper(clean));\n    print("Length:", strlen(clean));\n    print("Contains GPX:", str_contains(clean, "GPX"));\n    return 0;\n}',
            "functions": [
                {"name": "strlen", "sig": "fn strlen(s: string) -> int", "desc": "Returns the character length of string s (alias: str_len)."},
                {"name": "substr", "sig": "fn substr(s: string, start: int, length: int) -> string", "desc": "Extracts a substring of given length beginning at 0-based index start."},
                {"name": "str_char_at", "sig": "fn str_char_at(s: string, index: int) -> char", "desc": "Returns the character at 0-based index."},
                {"name": "str_contains", "sig": "fn str_contains(s: string, sub: string) -> bool", "desc": "Returns true if sub appears inside s."},
                {"name": "str_starts_with", "sig": "fn str_starts_with(s: string, prefix: string) -> bool", "desc": "Returns true if s starts with prefix."},
                {"name": "str_ends_with", "sig": "fn str_ends_with(s: string, suffix: string) -> bool", "desc": "Returns true if s ends with suffix."},
                {"name": "str_index_of", "sig": "fn str_index_of(s: string, sub: string) -> int", "desc": "Returns first 0-based index of sub in s, or -1 if absent."},
                {"name": "str_concat", "sig": "fn str_concat(s1: string, s2: string) -> string", "desc": "Concatenates s1 and s2 (same as s1 + s2)."},
                {"name": "str_to_upper", "sig": "fn str_to_upper(s: string) -> string", "desc": "Converts ASCII letters to uppercase."},
                {"name": "str_to_lower", "sig": "fn str_to_lower(s: string) -> string", "desc": "Converts ASCII letters to lowercase."},
                {"name": "str_trim", "sig": "fn str_trim(s: string) -> string", "desc": "Removes leading and trailing spaces/tabs/newlines."},
                {"name": "str_replace", "sig": "fn str_replace(s: string, old_sub: string, new_sub: string) -> string", "desc": "Replaces occurrences of old_sub with new_sub."},
                {"name": "str_cmp", "sig": "fn str_cmp(s1: string, s2: string) -> int", "desc": "Lexicographically compares strings (0 if equal, <0 or >0 otherwise)."},
                {"name": "str_from_int", "sig": "fn str_from_int(val: int) -> string", "desc": "Converts integer val to decimal string (alias: int_to_str)."},
                {"name": "str_to_int", "sig": "fn str_to_int(s: string) -> int", "desc": "Parses decimal string s to an integer."}
            ]
        },
        "<math.gpx>": {
            "category": "Core & System",
            "title": "Mathematical Functions & Constants",
            "description": "Floating-point trigonometry, powers, logarithms, rounding, min/max, plus PI and E constants.",
            "example": '#include <math.gpx>\n\nfn main() -> int {\n    let hyp = sqrt(pow(3.0, 2.0) + pow(4.0, 2.0));\n    print("Hypotenuse:", hyp);\n    print("PI:", PI);\n    return 0;\n}',
            "functions": [
                {"name": "sqrt", "sig": "fn sqrt(x: double) -> double", "desc": "Computes principal square root of x."},
                {"name": "pow", "sig": "fn pow(base: double, exp: double) -> double", "desc": "Computes base raised to power exp."},
                {"name": "abs", "sig": "fn abs(x: int) -> int", "desc": "Computes integer absolute value."},
                {"name": "fabs", "sig": "fn fabs(x: double) -> double", "desc": "Computes floating-point absolute value."},
                {"name": "floor", "sig": "fn floor(x: double) -> double", "desc": "Rounds x down to largest integer not greater than x."},
                {"name": "ceil", "sig": "fn ceil(x: double) -> double", "desc": "Rounds x up to smallest integer not less than x."},
                {"name": "round", "sig": "fn round(x: double) -> double", "desc": "Rounds x to nearest integer value."},
                {"name": "sin", "sig": "fn sin(rad: double) -> double", "desc": "Computes sine of angle in radians."},
                {"name": "cos", "sig": "fn cos(rad: double) -> double", "desc": "Computes cosine of angle in radians."},
                {"name": "tan", "sig": "fn tan(rad: double) -> double", "desc": "Computes tangent of angle in radians."},
                {"name": "log", "sig": "fn log(x: double) -> double", "desc": "Computes natural logarithm (base e) of x."},
                {"name": "exp", "sig": "fn exp(x: double) -> double", "desc": "Computes e raised to power x."},
                {"name": "min", "sig": "fn min(a: double, b: double) -> double", "desc": "Returns smaller of a and b."},
                {"name": "max", "sig": "fn max(a: double, b: double) -> double", "desc": "Returns larger of a and b."}
            ]
        },
        "<memory.gpx>": {
            "category": "Core & System",
            "title": "Dynamic Heap Memory & Arenas",
            "description": "Explicit heap allocation (malloc, calloc, realloc, free) tracked cleanly by the IR VM leak detector.",
            "example": '#include <memory.gpx>\n\nfn main() -> int {\n    let buf: *int = calloc(4, sizeof(int));\n    buf[0] = 100;\n    buf[1] = 200;\n    print("buf[0] =", buf[0], "buf[1] =", buf[1]);\n    free(buf);\n    return 0;\n}',
            "functions": [
                {"name": "malloc", "sig": "fn malloc(size: int) -> *void", "desc": "Allocates size bytes of uninitialized heap memory."},
                {"name": "calloc", "sig": "fn calloc(num: int, size: int) -> *void", "desc": "Allocates num * size bytes of zero-initialized heap memory."},
                {"name": "realloc", "sig": "fn realloc(ptr: *void, new_size: int) -> *void", "desc": "Resizes an existing heap allocation to new_size bytes."},
                {"name": "free", "sig": "fn free(ptr: *void) -> void", "desc": "Releases previously allocated heap memory."},
                {"name": "memcpy", "sig": "fn memcpy(dest: *void, src: *void, n: int) -> *void", "desc": "Copies n bytes from src to dest."},
                {"name": "memset", "sig": "fn memset(dest: *void, val: int, n: int) -> *void", "desc": "Fills first n bytes of dest with byte val."},
                {"name": "memcmp", "sig": "fn memcmp(s1: *void, s2: *void, n: int) -> int", "desc": "Compares first n bytes of memory blocks s1 and s2."}
            ]
        },
        "<datetime.gpx>": {
            "category": "Utilities & Formats",
            "title": "Date and Time Utilities",
            "description": "Wall-clock date calculations, ISO-8601 timestamp formatting, leap-year logic, and calendar math.",
            "example": '#include <datetime.gpx>\n\nfn main() -> int {\n    let dt = DateTime::from_timestamp(1700000000);\n    print("Formatted:", dt.format());\n    print("Year:", dt.year, "| Leap:", dt.is_leap_year());\n    return 0;\n}',
            "structs": [
                {
                    "name": "DateTime",
                    "desc": "Calendar date and 24-hour clock structure.",
                    "fields": ["pub year: int", "pub month: int", "pub day: int", "pub hour: int", "pub minute: int", "pub second: int", "pub timestamp: int"],
                    "methods": [
                        "is_leap_year(self: DateTime) -> bool",
                        "days_in_month(self: DateTime) -> int",
                        "diff_seconds(self: DateTime, other: DateTime) -> int",
                        "format(self: DateTime) -> string"
                    ],
                    "constructor": "DateTime::now() | DateTime::from_timestamp(ts: int)"
                }
            ]
        },
        "<json.gpx>": {
            "category": "Utilities & Formats",
            "title": "JSON Parser & Serializer",
            "description": "Recursive-descent JSON AST builder, object/array navigator, and pretty string serializer.",
            "example": '#include <json.gpx>\n\nfn main() -> int {\n    let root = JsonNode::new_object();\n    root.add_property("lang", JsonNode::new_string("GPX"));\n    root.add_property("version", JsonNode::new_int(1));\n    print(root.to_string());\n    return 0;\n}',
            "structs": [
                {
                    "name": "JsonNode",
                    "desc": "AST node representing JSON_NULL, JSON_BOOL, JSON_INT, JSON_STRING, JSON_ARRAY, or JSON_OBJECT.",
                    "fields": ["pub kind: int", "pub str_val: string", "pub int_val: int", "pub bool_val: bool", "pub key: string"],
                    "methods": [
                        "add_property(self: *JsonNode, key: string, val: *JsonNode)",
                        "get_property(self: *JsonNode, key: string) -> *JsonNode",
                        "get_string(self: *JsonNode, key: string) -> string",
                        "get_int(self: *JsonNode, key: string) -> int",
                        "get_bool(self: *JsonNode, key: string) -> bool",
                        "add_element(self: *JsonNode, elem: *JsonNode)",
                        "to_string(self: *JsonNode) -> string"
                    ],
                    "constructor": "JsonNode::new_object() | JsonNode::new_array() | JsonNode::new_string(s) | JsonNode::new_int(v)"
                }
            ],
            "functions": [
                {"name": "json_parse", "sig": "fn json_parse(json_str: string) -> *JsonNode", "desc": "Parses JSON text into a JsonNode tree or returns null on syntax error."}
            ]
        },
        "<path.gpx>": {
            "category": "Utilities & Formats",
            "title": "Cross-Platform Path Utilities",
            "description": "Path segment joining, basename extraction, directory lookup, and file extension checks.",
            "example": '#include <path.gpx>\n\nfn main() -> int {\n    let p = path_join("src", "main.gpx");\n    print("Path:", p, "| Ext:", path_extension(p));\n    return 0;\n}',
            "functions": [
                {"name": "path_join", "sig": "fn path_join(a: string, b: string) -> string", "desc": "Joins directory and file segments cleanly."},
                {"name": "path_basename", "sig": "fn path_basename(p: string) -> string", "desc": "Extracts trailing filename from a path."},
                {"name": "path_dirname", "sig": "fn path_dirname(p: string) -> string", "desc": "Extracts parent directory component from path."},
                {"name": "path_extension", "sig": "fn path_extension(p: string) -> string", "desc": "Returns file extension including leading dot (e.g. '.gpx')."}
            ]
        },
        "<time.gpx>": {
            "category": "Utilities & Formats",
            "title": "Clocks, Sleep & Stopwatch",
            "description": "Millisecond and Unix-second timestamps, sleep timers, and an OOP Stopwatch benchmark helper.",
            "example": '#include <time.gpx>\n\nfn main() -> int {\n    let sw = Stopwatch::start();\n    sleep_ms(50);\n    print("Elapsed ms:", sw.elapsed_ms());\n    return 0;\n}',
            "structs": [
                {
                    "name": "Stopwatch",
                    "desc": "High-resolution elapsed timer.",
                    "fields": ["start_ms: int"],
                    "methods": ["elapsed_ms(self: Stopwatch) -> int", "reset(self: *Stopwatch)"],
                    "constructor": "Stopwatch::start() -> Stopwatch"
                }
            ],
            "functions": [
                {"name": "time_now_ms", "sig": "fn time_now_ms() -> int", "desc": "Returns current monotonic/system clock in milliseconds."},
                {"name": "time_now_sec", "sig": "fn time_now_sec() -> int", "desc": "Returns Unix epoch time in seconds."},
                {"name": "sleep_ms", "sig": "fn sleep_ms(ms: int) -> int", "desc": "Pauses execution for ms milliseconds."}
            ]
        },
        "<random.gpx>": {
            "category": "Utilities & Formats",
            "title": "Pseudo-Random Generator (PRNG)",
            "description": "Deterministic seeded RNG struct producing bounded integers, unit floats, booleans, and choices.",
            "example": '#include <random.gpx>\n\nfn main() -> int {\n    let rng = RNG::new(42);\n    print("Dice roll:", rng.rand_int(1, 6));\n    print("Coin flip:", rng.rand_bool());\n    return 0;\n}',
            "structs": [
                {
                    "name": "RNG",
                    "desc": "Seeded Linear Congruential PRNG.",
                    "fields": ["state: int"],
                    "methods": [
                        "next(self: *RNG) -> int",
                        "rand_int(self: *RNG, min_val: int, max_val: int) -> int",
                        "rand_float(self: *RNG) -> double",
                        "rand_bool(self: *RNG) -> bool",
                        "rand_choice(self: *RNG, a: int, b: int) -> int"
                    ],
                    "constructor": "RNG::new(seed: int) -> RNG"
                }
            ]
        },
        "<env.gpx>": {
            "category": "Utilities & Formats",
            "title": "Environment & Process Control",
            "description": "Inspect environment variables, host OS platform name, or terminate cleanly.",
            "example": '#include <env.gpx>\n\nfn main() -> int {\n    print("Host OS:", env_os_name());\n    return 0;\n}',
            "functions": [
                {"name": "env_get", "sig": "fn env_get(key: string) -> string", "desc": "Looks up environment variable value or returns empty string."},
                {"name": "env_os_name", "sig": "fn env_os_name() -> string", "desc": "Returns 'windows', 'linux', 'darwin', or 'vega-baremetal'."},
                {"name": "exit_process", "sig": "fn exit_process(code: int)", "desc": "Exits immediately with the given process exit code."}
            ]
        },
        "<test.gpx>": {
            "category": "Utilities & Formats",
            "title": "Unit Testing & Assertions",
            "description": "Lightweight OOP TestSuite framework providing assertions, string equality checks, and pass/fail summaries for `gpx pkg test`.",
            "example": '#include <test.gpx>\n\nfn main() -> int {\n    let ts = TestSuite::new();\n    ts.assert_eq(2 + 2, 4, "Addition works");\n    ts.assert_true(10 > 3, "Comparison passes");\n    ts.assert_str_eq("GPX", "GPX", "String match");\n    return ts.summary();\n}',
            "structs": [
                {
                    "name": "TestSuite",
                    "desc": "Stateful unit test runner tracking passed and failed assertion counts.",
                    "fields": ["passed: int", "failed: int"],
                    "methods": [
                        "assert_true(self: *TestSuite, cond: bool, test_name: string) -> bool",
                        "assert_false(self: *TestSuite, cond: bool, test_name: string) -> bool",
                        "assert_eq(self: *TestSuite, actual: int, expected: int, test_name: string) -> bool",
                        "assert_str_eq(self: *TestSuite, actual: string, expected: string, test_name: string) -> bool",
                        "summary(self: TestSuite) -> int"
                    ],
                    "constructor": "TestSuite::new() -> TestSuite"
                }
            ]
        },
        "<list.gpx>": {
            "category": "DSA & Collections",
            "title": "Dynamic Array List (<list.gpx>)",
            "description": "Auto-growing contiguous integer array supporting push, pop, random access, and cleanup.",
            "example": '#include <list.gpx>\n\nfn main() -> int {\n    let l = list_create(4);\n    list_push(l, 10);\n    list_push(l, 20);\n    print("Len:", list_len(l), "Top:", list_pop(l));\n    list_free(l);\n    return 0;\n}',
            "functions": [
                {"name": "list_create", "sig": "fn list_create(initial_cap: int) -> *List", "desc": "Allocates a dynamic List with initial capacity."},
                {"name": "list_push", "sig": "fn list_push(l: *List, val: int)", "desc": "Appends val, automatically doubling capacity when full."},
                {"name": "list_pop", "sig": "fn list_pop(l: *List) -> int", "desc": "Removes and returns the last element."},
                {"name": "list_get", "sig": "fn list_get(l: *List, idx: int) -> int", "desc": "Returns element at index idx."},
                {"name": "list_set", "sig": "fn list_set(l: *List, idx: int, val: int)", "desc": "Updates element at index idx."},
                {"name": "list_len", "sig": "fn list_len(l: *List) -> int", "desc": "Returns number of active elements."},
                {"name": "list_free", "sig": "fn list_free(l: *List)", "desc": "Frees backing array and List struct."}
            ]
        },
        "<hashmap.gpx>": {
            "category": "DSA & Collections",
            "title": "Chaining Hash Map (<hashmap.gpx>)",
            "description": "Fast string-keyed associative map backed by DJB2 hashing and linked buckets.",
            "example": '#include <hashmap.gpx>\n\nfn main() -> int {\n    let m = map_create(16);\n    map_put(m, "score", 95);\n    print("Score:", map_get(m, "score"));\n    return 0;\n}',
            "functions": [
                {"name": "map_create", "sig": "fn map_create(num_buckets: int) -> *HashMap", "desc": "Creates a hash table with bucket array."},
                {"name": "map_put", "sig": "fn map_put(m: *HashMap, key: string, val: int)", "desc": "Inserts or updates key -> val mapping."},
                {"name": "map_get", "sig": "fn map_get(m: *HashMap, key: string) -> int", "desc": "Retrieves value for key (0 if absent)."},
                {"name": "map_has", "sig": "fn map_has(m: *HashMap, key: string) -> bool", "desc": "Returns true if key exists in map."},
                {"name": "map_len", "sig": "fn map_len(m: *HashMap) -> int", "desc": "Returns total key count."}
            ]
        },
        "<tree.gpx>": {
            "category": "DSA & Collections",
            "title": "Binary Search Tree (<tree.gpx>)",
            "description": "Ordered Binary Search Tree supporting logarithmic search, insert, min, max, and cleanup.",
            "example": '#include <tree.gpx>\n\nfn main() -> int {\n    let t = bst_create();\n    bst_insert(t, 50);\n    bst_insert(t, 20);\n    bst_insert(t, 80);\n    print("Min:", bst_min(t), "Max:", bst_max(t));\n    return 0;\n}',
            "functions": [
                {"name": "bst_create", "sig": "fn bst_create() -> *BST", "desc": "Allocates an empty Binary Search Tree."},
                {"name": "bst_insert", "sig": "fn bst_insert(t: *BST, val: int)", "desc": "Inserts integer val while preserving BST ordering."},
                {"name": "bst_search", "sig": "fn bst_search(t: *BST, val: int) -> bool", "desc": "Returns true if val exists in tree."},
                {"name": "bst_min", "sig": "fn bst_min(t: *BST) -> int", "desc": "Returns minimum stored value."},
                {"name": "bst_max", "sig": "fn bst_max(t: *BST) -> int", "desc": "Returns maximum stored value."}
            ]
        },
        "<graph.gpx>": {
            "category": "DSA & Collections",
            "title": "Graph & Traversal (<graph.gpx>)",
            "description": "Adjacency-matrix directed/undirected Graph supporting BFS, DFS, and degree queries.",
            "example": '#include <graph.gpx>\n\nfn main() -> int {\n    let g = graph_create(4, false);\n    graph_add_edge(g, 0, 1, 1);\n    graph_add_edge(g, 1, 2, 1);\n    print("Has edge 0-1:", graph_has_edge(g, 0, 1));\n    return 0;\n}',
            "functions": [
                {"name": "graph_create", "sig": "fn graph_create(num_vertices: int, is_directed: bool) -> *Graph", "desc": "Allocates graph with vertex matrix."},
                {"name": "graph_add_edge", "sig": "fn graph_add_edge(g: *Graph, u: int, v: int, weight: int)", "desc": "Adds weighted edge between u and v."},
                {"name": "graph_has_edge", "sig": "fn graph_has_edge(g: *Graph, u: int, v: int) -> bool", "desc": "Checks if edge (u, v) exists."},
                {"name": "graph_degree", "sig": "fn graph_degree(g: *Graph, u: int) -> int", "desc": "Returns out-degree of vertex u."}
            ]
        },
        "<algorithms.gpx>": {
            "category": "DSA & Collections",
            "title": "Sorting & Searching Algorithms",
            "description": "In-place Quicksort, Insertion Sort, Bubble Sort, Binary Search, and array extrema helpers.",
            "example": '#include <algorithms.gpx>\n\nfn main() -> int {\n    let arr: [int; 4] = [40, 10, 30, 20];\n    sort_quick(&arr[0], 4);\n    print("Sorted min:", arr[0], "Binary search 30:", search_binary(&arr[0], 4, 30));\n    return 0;\n}',
            "functions": [
                {"name": "sort_quick", "sig": "fn sort_quick(arr: *int, n: int)", "desc": "Sorts array in O(n log n) average time using Quicksort."},
                {"name": "sort_insertion", "sig": "fn sort_insertion(arr: *int, n: int)", "desc": "Sorts array using adaptive Insertion Sort."},
                {"name": "sort_bubble", "sig": "fn sort_bubble(arr: *int, n: int)", "desc": "Educational early-exit Bubble Sort."},
                {"name": "search_binary", "sig": "fn search_binary(arr: *int, n: int, target: int) -> int", "desc": "Returns 0-based index of target in sorted array or -1."},
                {"name": "array_min", "sig": "fn array_min(arr: *int, n: int) -> int", "desc": "Finds smallest integer in array."}
            ]
        },
        "<draw.gpx>": {
            "category": "Creative & Embedded",
            "title": "2D Canvas & Turtle Graphics",
            "description": "Beginner-friendly turtle navigation, shapes, RGB pen control, and SVG / PPM image export.",
            "example": '#include <draw.gpx>\n\nfn main() -> int {\n    draw_init(300, 300);\n    draw_set_pen(0, 200, 255, 2);\n    repeat 5 {\n        draw_forward(80.0);\n        draw_right(144.0);\n    }\n    draw_render_svg("star.svg");\n    return 0;\n}',
            "functions": [
                {"name": "draw_init", "sig": "fn draw_init(width: int, height: int) -> int", "desc": "Initializes 2D RGB canvas centered at (w/2, h/2)."},
                {"name": "draw_set_pen", "sig": "fn draw_set_pen(r: int, g: int, b: int, width: int) -> int", "desc": "Sets RGB pen color (0-255) and stroke thickness."},
                {"name": "draw_forward", "sig": "fn draw_forward(distance: double) -> int", "desc": "Moves turtle forward by distance pixels."},
                {"name": "draw_right", "sig": "fn draw_right(angle_degrees: double) -> int", "desc": "Turns turtle clockwise by degrees."},
                {"name": "draw_circle", "sig": "fn draw_circle(cx: int, cy: int, radius: int, fill: int) -> int", "desc": "Draws outline or filled circle."},
                {"name": "draw_render_svg", "sig": "fn draw_render_svg(filepath: string) -> int", "desc": "Exports recorded vector drawing to SVG file."}
            ]
        },
        "<sound.gpx>": {
            "category": "Creative & Embedded",
            "title": "8-Bit Chiptune Audio Synthesizer",
            "description": "Software sound synthesizer generating square, sine, triangle, and sawtooth tones, arcade SFX, and WAV export.",
            "example": '#include <sound.gpx>\n\nfn main() -> int {\n    sound_play_note("C4", 200);\n    sound_play_note("E4", 200);\n    sound_sfx_coin();\n    return 0;\n}',
            "functions": [
                {"name": "sound_beep", "sig": "fn sound_beep(frequency_hz: int, duration_ms: int) -> int", "desc": "Synthesizes a square-wave beep at frequency_hz."},
                {"name": "sound_play_note", "sig": "fn sound_play_note(note_name: string, duration_ms: int) -> int", "desc": "Plays musical note ('C4', 'A#4', etc.)."},
                {"name": "sound_sfx_coin", "sig": "fn sound_sfx_coin() -> int", "desc": "Plays classic 8-bit coin pickup chime."},
                {"name": "sound_sfx_laser", "sig": "fn sound_sfx_laser() -> int", "desc": "Plays downward frequency-sweep laser SFX."},
                {"name": "sound_export_wav", "sig": "fn sound_export_wav(path: string, wave_type: int, freq_hz: int, ms: int) -> int", "desc": "Renders waveform directly into a PCM .wav file."}
            ]
        },
        "<vega/bsp.gpx>": {
            "category": "Creative & Embedded",
            "title": "VEGA RISC-V Bare-Metal HAL",
            "description": "Board Support Package for CDAC THEJAS32 / VEGA RISC-V processors: UART, GPIO, timers, and RV32IM telemetry.",
            "example": '#include <vega/bsp.gpx>\n\nfn main() -> int {\n    UART0_init(115200);\n    GPIO_set_pin_mode(31, 1);\n    GPIO_write_pin(31, 1);\n    udelay(250000);\n    GPIO_write_pin(31, 0);\n    return 0;\n}',
            "functions": [
                {"name": "UART0_init", "sig": "fn UART0_init(baudrate: int)", "desc": "Configures UART0 serial peripheral at baudrate bps."},
                {"name": "GPIO_set_pin_mode", "sig": "fn GPIO_set_pin_mode(pin: int, mode: int)", "desc": "Configures GPIO pin direction (0 = Input, 1 = Output)."},
                {"name": "GPIO_write_pin", "sig": "fn GPIO_write_pin(pin: int, state: int)", "desc": "Drives digital HIGH (1) or LOW (0) on hardware GPIO pin."},
                {"name": "GPIO_read_pin", "sig": "fn GPIO_read_pin(pin: int) -> int", "desc": "Samples digital state of GPIO pin."},
                {"name": "udelay", "sig": "fn udelay(microseconds: int)", "desc": "Accurate hardware cycle delay via RV32IM mcycle counter."}
            ]
        }
    },
    "guides": {
        "quickstart": {
            "title": "1. 60-Second Quickstart & Setup",
            "subtitle": "Install GPX, run your first program in the VM, compile a native binary, and launch the REPL.",
            "badge": "Start Here",
            "sections": [
                {
                    "heading": "Installation Options",
                    "body": "Install from GitHub with Python 3.10+ (or download pre-built binaries from GitHub Releases). GCC or Clang is only needed when compiling native binaries with `-o` — the built-in `--run` VM works standalone with zero dependencies.",
                    "code": "# Clone & install from source\ngit clone https://github.com/nishit0072e/gpx-lang.git\ncd gpx-lang\npip install -e .\n\n# Or direct pip install from GitHub\npip install git+https://github.com/nishit0072e/gpx-lang.git\n\n# Verify installation\ngpx --version\ngpx --help"
                },
                {
                    "heading": "Hello World (VM vs Native vs Project)",
                    "body": "Create `hello.gpx` and either execute it instantly in the IR Virtual Machine (`--run`), compile to an optimized executable (`-o`), or scaffold a structured package (`gpx new`).",
                    "code": "fn main() -> int {\n    print(\"Hello from GPX!\");\n    return 0;\n}\n\n// Terminal commands:\n// gpx hello.gpx --run          (Instant VM execution)\n// gpx hello.gpx -o hello.exe   (Native binary via GCC)\n// gpx new my_app               (Scaffold structured project)"
                }
            ],
            "content": "1. Create hello.gpx with fn main() -> int { print(\"Hello from GPX!\"); return 0; }\n2. Run directly: gpx hello.gpx --run\n3. Compile native: gpx hello.gpx -o hello.exe\n4. Interactive REPL: gpx\n5. New project: gpx new my_app"
        },
        "basics": {
            "title": "2. Syntax, Types & Control Flow",
            "subtitle": "Variables, static types with inference, pointers, fixed arrays, conditionals, and ergonomic loops.",
            "badge": "Core Language",
            "sections": [
                {
                    "heading": "Variables, Constants & Type Inference",
                    "body": "Use `let` for local variables (type annotations are optional when initialized) and `const` for compile-time constants. Primitive types cover `byte` (1B), `short` (2B), `int` (4B/8B runtime), `long` (8B), `float`, `double`, `bool`, `char`, `string`, pointers `*T`, and arrays `[T; N]`.",
                    "code": "fn main() -> int {\n    let age = 25;                 // Inferred int\n    let pi: double = 3.14159;     // Explicit double\n    const MAX_USERS: int = 100;   // Constant\n    let nums: [int; 3] = [10, 20, 30];\n\n    print(\"Age:\", age, \"First num:\", nums[0]);\n    return 0;\n}"
                },
                {
                    "heading": "Conditionals & Ergonomic Loops",
                    "body": "GPX supports both C-style loops and beginner-friendly constructs (`for i in 0..N`, `repeat N`, `and`/`or`/`not`, and `when`/`switch`).",
                    "code": "fn main() -> int {\n    let score = 88;\n    if score >= 90 {\n        print(\"Grade A\");\n    } else if score >= 80 {\n        print(\"Grade B\");\n    } else {\n        print(\"Keep going\");\n    }\n\n    for i in 0..5 {\n        printf(\"%d \", i);\n    }\n    print(\"\");\n\n    repeat 3 {\n        print(\"Echo!\");\n    }\n    return 0;\n}"
                }
            ],
            "content": "Variables: let x = 10; const Y: int = 20;\nControl flow: if / else if / else, while, for i in 0..10, repeat 5, switch/when."
        },
        "oop": {
            "title": "3. Object-Oriented Programming (OOP)",
            "subtitle": "Zero-overhead structs, `pub`/`priv` access modifiers, interface contracts, receiver methods, and operator overloading.",
            "badge": "OOP & Design",
            "sections": [
                {
                    "heading": "Encapsulation & Interfaces",
                    "body": "Mark struct fields `pub` or `priv`. The semantic analyzer guarantees `priv` members are accessible only inside the struct's own receiver methods. Declare contracts with `interface` and implement them with `struct Foo implements Bar`.",
                    "code": "interface Printable {\n    fn to_string(self: *Self) -> string;\n}\n\nstruct BankAccount implements Printable {\n    pub owner: string,\n    priv balance: int\n}\n\nfn BankAccount::new(owner: string, bal: int) -> BankAccount {\n    return BankAccount { owner: owner, balance: bal };\n}\n\nfn (self: *BankAccount) deposit(amt: int) {\n    if amt > 0 { self->balance = self->balance + amt; }\n}\n\nfn BankAccount.to_string(self: *BankAccount) -> string {\n    return \"Owner: \" + self->owner;\n}"
                },
                {
                    "heading": "Operator Overloading",
                    "body": "Overload `+`, `-`, `*`, `/`, `%`, `==`, `!=`, `<`, `<=`, `>`, `>=` cleanly using receiver syntax. Compiles down to direct zero-overhead static function calls across all targets.",
                    "code": "struct Vector2D {\n    pub x: int,\n    pub y: int\n}\n\nfn (self: Vector2D) + (other: Vector2D) -> Vector2D {\n    return Vector2D { x: self.x + other.x, y: self.y + other.y };\n}\n\nfn main() -> int {\n    let a = Vector2D { x: 10, y: 20 };\n    let b = Vector2D { x: 5, y: 15 };\n    let c = a + b;\n    print(\"c =\", c.x, c.y);\n    return 0;\n}"
                }
            ],
            "content": "1. Access Modifiers: pub and priv.\n2. Interfaces: interface Name { ... } implemented via struct Type implements Name.\n3. Receiver Methods: fn (self: *Type) method().\n4. Operator Overloading: fn (self: Vector2D) + (other: Vector2D) -> Vector2D."
        },
        "modules": {
            "title": "4. Modules, Generics & Memory",
            "subtitle": "Multi-file namespaced imports, compile-time monomorphized generics, and pointer safety.",
            "badge": "Scale & Safety",
            "sections": [
                {
                    "heading": "Multi-File Imports & Namespaces",
                    "body": "Organize larger projects using `#include <header.gpx>` for standard headers or `import ... as ...` / `from ... import ...` for namespaced user modules with circular-import detection.",
                    "code": "import \"math_utils.gpx\" as math;\nfrom \"geometry.gpx\" import Point;\n\nfn main() -> int {\n    let sum = math.add(10, 20);\n    let p = Point { x: sum, y: 0 };\n    print(p.x);\n    return 0;\n}"
                },
                {
                    "heading": "Parametric Generics (Monomorphization)",
                    "body": "Write generic functions and structs once using `<T>`. GPX specializes each concrete instantiation at compile time with zero runtime boxing overhead.",
                    "code": "struct Pair<A, B> {\n    first: A,\n    second: B\n}\n\nfn identity<T>(x: T) -> T {\n    return x;\n}\n\nfn main() -> int {\n    let p = Pair<int, string> { first: 42, second: \"GPX\" };\n    print(identity<int>(p.first), p.second);\n    return 0;\n}"
                }
            ],
            "content": "Multi-file imports (import \"file.gpx\" as alias; from \"file.gpx\" import sym;), compile-time monomorphized generics (struct Pair<A, B>), and deterministic heap allocation with leak/use-after-free checks."
        },
        "tooling": {
            "title": "5. Package Manager, Formatter & Linter",
            "subtitle": "Project scaffolding with gpx.toml, dependency bundles, canonical formatting, and static linting.",
            "badge": "Workflow",
            "sections": [
                {
                    "heading": "Project Scaffolding (`gpx new` & `gpx pkg`)",
                    "body": "Initialize runnable applications or libraries in seconds with templates (`cli`, `lib`, `riscv`, `web`), run project tests, or pack portable `.gpxpkg` archives.",
                    "code": "# Scaffold a new CLI project\ngpx new hello_world --template cli\ncd hello_world\n\n# Build, run, test, or bundle\ngpx pkg build\ngpx pkg run\ngpx pkg test\ngpx pkg pack"
                },
                {
                    "heading": "Code Formatter (`gpx fmt`) & Static Linter (`gpx lint`)",
                    "body": "Enforce consistent 4-space style (`gpx fmt`) and detect unused variables (`GPX-W301`), unreachable code (`GPX-W201`), and naming conventions (`GPX-W101`–`W104`).",
                    "code": "# Auto-format source files (or check in CI)\ngpx fmt src/\ngpx fmt src/ --check\n\n# Run static analyzer diagnostics\ngpx lint src/main.gpx"
                }
            ],
            "content": "GPX Developer Suite:\n- gpx new <name> / gpx pkg init|build|run|test|pack\n- gpx fmt <file> [--check]\n- gpx lint <file>\n- gpx doc [symbol] [--serve] [--build]\n- gpx upgrade"
        },
        "debugger": {
            "title": "6. Time-Travel Debugger, REPL & RISC-V",
            "subtitle": "Step forward and backward through execution, inspect heap blocks, and validate RISC-V budgets pre-flash.",
            "badge": "Inspection",
            "sections": [
                {
                    "heading": "Interactive Time-Travel Debugger & Persistent REPL",
                    "body": "Run `gpx file.gpx --debug` (or `.step <expr>` inside the `gpx` REPL) to inspect variables, TAC registers, and heap allocations line-by-line — including rewinding backwards (`back` / `stepBack`). REPL sessions automatically save up to 1,000 commands to `~/.gpx_history`.",
                    "code": "# Launch interactive step debugger\ngpx examples/07_pointers_and_recursion.gpx --debug\n\n# Launch REPL with persistent history\ngpx --repl\n\n# Inspect every compiler stage in one command\ngpx examples/01_arithmetic.gpx --inspect"
                },
                {
                    "heading": "RISC-V Simulation & Pre-Flash Memory Budget",
                    "body": "Verify embedded firmware before touching hardware using `--reg` (RV32IM 32-bit register map & GPIO/UART telemetry) and `--mem` (Flash/RAM memory map & leak check).",
                    "code": "# Simulate execution on RV32IM / THEJAS32 core\ngpx firmware.gpx --riscv --reg\n\n# Inspect Flash/SRAM budget report\ngpx firmware.gpx --mem\n\n# Emit RISC-V assembly or WebAssembly .wasm\ngpx app.gpx --target riscv --emit\ngpx app.gpx --target wasm --run"
                }
            ],
            "content": "Debugging & Targets:\n- gpx <file> --debug (Time-travel memory inspector)\n- gpx --repl (Persistent ~/.gpx_history interactive shell)\n- gpx <file> --reg / --mem (RV32IM hardware & memory simulation)\n- gpx <file> --target wasm|riscv|c|wat"
        }
    },
    "cli_flags": [
        {"flag": "new <name>", "cat": "Project & Pkg", "desc": "Scaffold a new project (--template cli|lib|riscv|web)."},
        {"flag": "pkg <cmd>", "cat": "Project & Pkg", "desc": "Run init, add, remove, install, list, build, run, test, or pack."},
        {"flag": "fmt <path>", "cat": "Tooling", "desc": "Format source code to canonical 4-space GPX style (--check for CI)."},
        {"flag": "lint <path>", "cat": "Tooling", "desc": "Detect unused variables (GPX-W301), dead code (GPX-W201), style issues."},
        {"flag": "doc [query]", "cat": "Tooling", "desc": "Search docs in terminal or launch portal (--serve, --build)."},
        {"flag": "upgrade", "cat": "Tooling", "desc": "Self-update GPX compiler from GitHub."},
        {"flag": "--run", "cat": "Execution & Debug", "desc": "Execute immediately in the built-in IR Virtual Machine without GCC."},
        {"flag": "--repl, -i", "cat": "Execution & Debug", "desc": "Start interactive GPX shell with persistent ~/.gpx_history."},
        {"flag": "--debug, --step", "cat": "Execution & Debug", "desc": "Launch Time-Travel Step Debugger & Memory Inspector."},
        {"flag": "--reg", "cat": "Execution & Debug", "desc": "Display RISC-V 32-bit register map (x0-x31) and peripheral log."},
        {"flag": "--mem", "cat": "Execution & Debug", "desc": "Display pre-flash memory layout and SRAM/Flash budget check."},
        {"flag": "--tutorial", "cat": "Execution & Debug", "desc": "Launch interactive Story/Adventure terminal tutorial."},
        {"flag": "--lsp / --dap", "cat": "Execution & Debug", "desc": "Start IDE Language Server (LSP) or Debug Adapter (DAP) over stdio."},
        {"flag": "--check", "cat": "Inspection", "desc": "Run Lexer, Parser & Semantic type checking without codegen."},
        {"flag": "--tokens", "cat": "Inspection", "desc": "Print lexical token stream and exit."},
        {"flag": "--ast", "cat": "Inspection", "desc": "Print parsed Abstract Syntax Tree and exit."},
        {"flag": "--ir --opt", "cat": "Inspection", "desc": "Print Three-Address Code IR (with optimizer passes when --opt set)."},
        {"flag": "--inspect", "cat": "Inspection", "desc": "Print full end-to-end compiler pipeline stages in one view."},
        {"flag": "-o <path>", "cat": "Backends", "desc": "Compile native binary (.exe/ELF), .c, .s, .wasm, or .wat output."},
        {"flag": "--target <arch>", "cat": "Backends", "desc": "Select target: c (default), riscv, wasm, or wat."},
        {"flag": "--emit", "cat": "Backends", "desc": "Print generated target code directly to stdout (--emit-c/asm/wat/wasm)."},
        {"flag": "--save-c", "cat": "Backends", "desc": "Keep intermediate generated .c source alongside native binary."}
    ],
    "error_codes": [
        {"code": "E001", "title": "Unknown Type", "bad": "let x: Strng = \"hi\";", "err": "error[E001]: Unknown type annotation 'Strng' for variable 'x'", "fix": "let x: string = \"hi\";"},
        {"code": "E002", "title": "Duplicate Declaration", "bad": "struct Point { x: int, x: int }", "err": "error[E002]: Duplicate field 'x' in 'Point'", "fix": "struct Point { x: int, y: int }"},
        {"code": "E003", "title": "Type Mismatch", "bad": "let x: int = \"hello\";", "err": "error[E003]: Type mismatch for variable 'x': declared as 'int', but cannot assign 'string'", "fix": "let x: string = \"hello\";"},
        {"code": "E004", "title": "Undefined Identifier", "bad": "let score = 10; print(scroe);", "err": "error[E004]: Undefined identifier 'scroe'. Did you mean 'score'?", "fix": "let score = 10; print(score);"},
        {"code": "E005", "title": "Undefined Function (+ Header Hints)", "bad": "prnt(\"Hello\");", "err": "error[E005]: Call to undefined function 'prnt'. Did you mean 'print'?", "fix": "print(\"Hello\");"},
        {"code": "E006", "title": "Invalid Member / Symbol Operation", "bad": "let n = 5; print(n.x);", "err": "error[E006]: Cannot access member 'x' on non-struct/non-union type 'int'", "fix": "Only access .field on struct/union values (or ->field on pointers)."},
        {"code": "E007", "title": "Invalid Array / Pointer Indexing", "bad": "let arr = [1, 2]; print(arr[\"0\"]);", "err": "error[E007]: Array index must be an integer, got 'string'", "fix": "let arr = [1, 2]; print(arr[0]);"},
        {"code": "E008", "title": "Missing Return Value", "bad": "fn sum() -> int { return; }", "err": "error[E008]: Function 'sum' must return a value of type 'int'", "fix": "fn sum() -> int { return 0; }"},
        {"code": "E009", "title": "Non-Boolean Condition", "bad": "let x = 5; if x { print(x); }", "err": "error[E009]: Condition in 'if' statement must evaluate to 'bool', got 'int'", "fix": "let x = 5; if x != 0 { print(x); }"},
        {"code": "E010", "title": "Break/Continue Outside Loop", "bad": "fn main() -> int { break; return 0; }", "err": "error[E010]: 'break' statement cannot be used outside of a loop or switch", "fix": "Place break or continue inside while, for, repeat, or switch blocks."},
        {"code": "E011", "title": "Private Field Violation", "bad": "let acc = BankAccount::new(\"A\", 10);\nprint(acc.balance);", "err": "error[E011]: Cannot access private field 'balance' of struct 'BankAccount' outside its methods", "fix": "Use a public getter method: acc.get_balance()."},
        {"code": "E012", "title": "Unknown Struct Member", "bad": "let p = Point { x: 1, y: 2 }; print(p.z);", "err": "error[E012]: Type 'Point' has no member named 'z'", "fix": "Check struct fields or method names on Point."},
        {"code": "E014", "title": "Assigning to Constant", "bad": "const PI = 3.14; PI = 3.0;", "err": "error[E014]: Cannot assign to constant 'PI'", "fix": "Declare mutable bindings with 'let' instead of 'const'."},
        {"code": "E021", "title": "Array Bounds Exceeded", "bad": "let a: [int; 2] = [1, 2]; print(a[5]);", "err": "error[E021]: Array index 5 out of bounds for array of size 2", "fix": "Use an index in range 0..1."},
        {"code": "E025", "title": "Invalid Binary Operator Operands", "bad": "let x = 1 + \"abc\";", "err": "error[E025]: Operator '+' only operates on numeric operands or string concatenation with '+', got 'int' and 'string'", "fix": "Convert integer explicitly: str_from_int(1) + \"abc\"."},
        {"code": "E030", "title": "Interface Contract Unsatisfied", "bad": "struct Bot implements Printable { id: int }", "err": "error[E030]: Struct 'Bot' does not implement required interface method 'to_string' from interface 'Printable'", "fix": "Implement fn Bot.to_string(self: *Bot) -> string { ... }."},
        {"code": "E033", "title": "Variable Shadowing / Redeclaration", "bad": "let x = 1; let x = 2;", "err": "error[E033]: Variable 'x' is already declared in the current scope", "fix": "Reassign directly using 'x = 2;' without repeating 'let'."},
        {"code": "E043", "title": "Argument Count Mismatch", "bad": "fn add(a: int, b: int) -> int { return a+b; }\nadd(1);", "err": "error[E043]: Function 'add' expects 2 arguments, got 1", "fix": "Pass both arguments: add(1, 2)."},
        {"code": "GPX-W201", "title": "Linter: Unreachable Code", "bad": "fn f() -> int { return 1; let z = 2; }", "err": "[GPX-W201] Unreachable statement detected after return", "fix": "Remove dead statements after return/break."},
        {"code": "GPX-W301", "title": "Linter: Unused Variable", "bad": "fn f() { let temp = 42; }", "err": "[GPX-W301] Variable 'temp' is declared but never used", "fix": "Use 'temp' or remove the unused declaration."}
    ],
    "presets": [
        {
            "id": "hello",
            "name": "Hello World & Loops",
            "cli": "gpx hello.gpx --run",
            "code": "fn main() -> int {\n    print(\"=== GPX Quickstart ===\");\n    for i in 1..4 {\n        print(\"Step:\", i);\n    }\n    return 0;\n}",
            "vm_out": "=== GPX Quickstart ===\nStep: 1\nStep: 2\nStep: 3\n[Program returned: 0]",
            "ir_out": "function main():\n    call print, \"=== GPX Quickstart ===\"\n    i = 1\nloop_start:\n    t0 = i < 4\n    jump_if_false t0, loop_end\n    call print, \"Step:\", i\n    i = i + 1\n    jump loop_start\nloop_end:\n    return 0",
            "reg_out": "PC: 0x00010148 | mstatus: 0x00001800 | mcycle: 1,420 | minstret: 64\nNo memory faults or exceptions detected."
        },
        {
            "id": "oop",
            "name": "OOP Vector2D Operator (+)",
            "cli": "gpx vector_demo.gpx --run",
            "code": "struct Vector2D {\n    pub x: int,\n    pub y: int\n}\n\nfn (self: Vector2D) + (other: Vector2D) -> Vector2D {\n    return Vector2D { x: self.x + other.x, y: self.y + other.y };\n}\n\nfn main() -> int {\n    let v1 = Vector2D { x: 10, y: 20 };\n    let v2 = Vector2D { x: 5,  y: 15 };\n    let v3 = v1 + v2;\n    print(\"Vector sum:\", v3.x, v3.y);\n    return 0;\n}",
            "vm_out": "Vector sum: 15 35\n[Program returned: 0]",
            "ir_out": "function Vector2D_operator_add(self, other):\n    t0 = self.x + other.x\n    t1 = self.y + other.y\n    res = { x: t0, y: t1 }\n    return res\n\nfunction main():\n    v3 = call Vector2D_operator_add, v1, v2\n    call print, \"Vector sum:\", v3.x, v3.y\n    return 0",
            "reg_out": "a0 (x10) = 15 | a1 (x11) = 35 | sp = 0x7FFFFFF0\nmcycle: 892 | Zero stack overflows detected."
        },
        {
            "id": "riscv",
            "name": "RISC-V VEGA LED Blink",
            "cli": "gpx led_toggle.gpx --riscv --reg",
            "code": "#include <vega/bsp.gpx>\n\nfn main() -> int {\n    GPIO_set_pin_mode(31, 1);\n    repeat 2 {\n        GPIO_write_pin(31, 1);\n        print(\"LED Status: ON\");\n        udelay(250000);\n        GPIO_write_pin(31, 0);\n        print(\"LED Status: OFF\");\n        udelay(250000);\n    }\n    return 0;\n}",
            "vm_out": "LED Status: ON\nLED Status: OFF\nLED Status: ON\nLED Status: OFF\n[Program returned: 0]",
            "ir_out": "function main():\n    call GPIO_set_pin_mode, 31, 1\n    // Unrolled/looped hardware MMIO GPIO & udelay TAC\n    call GPIO_write_pin, 31, 1\n    call udelay, 250000\n    call GPIO_write_pin, 31, 0\n    return 0",
            "reg_out": "RISC-V 32-BIT REGISTER MAP (RV32IM / THEJAS32)\n===================================================\n x2 (sp): 0x7FFFFFF0  |  x10 (a0): 0x00000000\n x3 (gp): 0x10000000  |  x18 (s2): 0x00000002\n PC: 0x0001036C  mcycle: 100,000,142  minstret: 142\n\n[PERIPHERAL SNAPSHOT]\n * GPIO Pins High : All Pins LOW (0)\n * Event Log      : [HW:LED] Pin 31 ON -> udelay(250ms) -> Pin 31 OFF"
        }
    ]
}


class GPXDocEngine:
    """Offline documentation renderer, terminal search engine, and local server."""

    @classmethod
    def search_terminal(cls, query: Optional[str] = None) -> None:
        if not query:
            print("=" * 72)
            print("  GPX Standard Libraries & Offline Documentation Index")
            print("=" * 72)
            for lib_name, lib_data in DOC_CATALOG["libraries"].items():
                print(f"  {lib_name:<18} - {lib_data['title']}")
            print("-" * 72)
            print("  Guides:")
            for g_key, g_data in DOC_CATALOG["guides"].items():
                print(f"  guide:{g_key:<12} - {g_data['title']}")
            print("=" * 72)
            print("  Usage: gpx doc <symbol_or_header> | gpx doc --serve | gpx doc --build")
            return

        q = query.lower().strip()
        matches = []

        # Check error codes first (e.g. E005)
        for err in DOC_CATALOG.get("error_codes", []):
            if q == err["code"].lower():
                print("=" * 72)
                print(f"  DIAGNOSTIC {err['code']}: {err['title']}")
                print("=" * 72)
                print(f"  Example Bad Code:\n    {err['bad']}\n")
                print(f"  Compiler Diagnostic:\n    {err['err']}\n")
                print(f"  How to Fix:\n    {err['fix']}")
                print("=" * 72)
                return

        # Check guides
        if q in DOC_CATALOG["guides"]:
            g = DOC_CATALOG["guides"][q]
            print("=" * 72)
            print(f"  GUIDE: {g['title']}")
            print("=" * 72)
            print(g["content"])
            print("=" * 72)
            return

        # Check library exact match
        for lib_name, lib_data in DOC_CATALOG["libraries"].items():
            if q in lib_name.lower():
                print("=" * 72)
                print(f"  HEADER: {lib_name} - {lib_data['title']}")
                print("=" * 72)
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
                print("=" * 72)
                return

        # Check functions / structs match
        for lib_name, lib_data in DOC_CATALOG["libraries"].items():
            for fn in lib_data.get("functions", []):
                if q in fn["name"].lower() or q in fn["desc"].lower():
                    matches.append((lib_name, "Function", fn["name"], fn["sig"], fn["desc"]))
            for st in lib_data.get("structs", []):
                if q in st["name"].lower() or q in st.get("desc", "").lower():
                    matches.append((lib_name, "Struct", st["name"], f"struct {st['name']}", st["desc"]))

        if matches:
            print("=" * 72)
            print(f"  GPX Documentation Results for '{query}' ({len(matches)} match(es))")
            print("=" * 72)
            for lib, kind, name, sig, desc in matches:
                print(f"  [{kind}] {name} (from {lib})")
                print(f"    Signature: {sig}")
                print(f"    Summary  : {desc}\n")
            print("=" * 72)
        else:
            print(f"[!] No documentation matches found for '{query}'. Try 'gpx doc' for full index.")

    @classmethod
    def generate_html_bundle(cls, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        catalog_json = json.dumps(DOC_CATALOG, indent=2).replace("</", "<\\/")

        template = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GPX Language Reference & Offline Documentation</title>
    <style>
        :root {
            --bg-main: #090d16;
            --bg-sidebar: #0f1624;
            --bg-surface: #151e30;
            --bg-hover: #1e2942;
            --bg-active: #22304d;
            --bg-code: #060911;
            --border: #24324d;
            --border-bright: #3b4f7a;
            --accent: #38bdf8;
            --accent-hover: #0ea5e9;
            --accent-purple: #a855f7;
            --accent-green: #10b981;
            --accent-amber: #f59e0b;
            --accent-rose: #f43f5e;
            --text-main: #f1f5f9;
            --text-muted: #94a3b8;
            --text-subtle: #64748b;
            --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
            --kw-color: #c084fc;
            --ty-color: #38bdf8;
            --str-color: #34d399;
            --num-color: #fbbf24;
            --cmt-color: #64748b;
            --prep-color: #f472b6;
        }
        body.light-theme {
            --bg-main: #f8fafc;
            --bg-sidebar: #ffffff;
            --bg-surface: #ffffff;
            --bg-hover: #f1f5f9;
            --bg-active: #e0f2fe;
            --bg-code: #0f172a;
            --border: #e2e8f0;
            --border-bright: #94a3b8;
            --accent: #0284c7;
            --accent-hover: #0369a1;
            --text-main: #0f172a;
            --text-muted: #475569;
            --text-subtle: #64748b;
            --shadow: 0 4px 16px rgba(15, 23, 42, 0.06);
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        html, body { height: 100%; overflow: hidden; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
            background: var(--bg-main);
            color: var(--text-main);
            display: flex;
            flex-direction: column;
            transition: background 0.2s ease, color 0.2s ease;
        }

        /* Top Navigation Header */
        .topbar {
            height: 58px;
            min-height: 58px;
            background: var(--bg-sidebar);
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 20px;
            z-index: 30;
        }
        .topbar-left { display: flex; align-items: center; gap: 14px; }
        .brand {
            display: flex;
            align-items: center;
            gap: 10px;
            cursor: pointer;
            font-weight: 800;
            font-size: 1.1rem;
            letter-spacing: -0.02em;
            color: var(--accent);
        }
        .brand-pill {
            font-size: 0.72rem;
            padding: 2px 8px;
            border-radius: 999px;
            background: rgba(56, 189, 248, 0.14);
            color: var(--accent);
            border: 1px solid rgba(56, 189, 248, 0.3);
            font-weight: 600;
        }
        .breadcrumbs {
            display: flex;
            align-items: center;
            gap: 8px;
            color: var(--text-muted);
            font-size: 0.85rem;
            margin-left: 10px;
            padding-left: 14px;
            border-left: 1px solid var(--border);
        }
        .topbar-actions { display: flex; align-items: center; gap: 10px; }
        .search-trigger {
            display: flex;
            align-items: center;
            gap: 8px;
            background: var(--bg-main);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 6px 12px;
            width: 280px;
            color: var(--text-muted);
            transition: border-color 0.2s;
        }
        .search-trigger:focus-within { border-color: var(--accent); }
        .search-trigger input {
            flex: 1;
            background: transparent;
            border: none;
            outline: none;
            color: var(--text-main);
            font-size: 0.86rem;
        }
        .kbd-hint {
            font-size: 0.7rem;
            padding: 2px 6px;
            border-radius: 4px;
            background: var(--bg-surface);
            border: 1px solid var(--border);
            color: var(--text-subtle);
            font-family: ui-monospace, monospace;
        }
        .icon-btn {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            color: var(--text-main);
            border-radius: 8px;
            padding: 7px 12px;
            font-size: 0.82rem;
            font-weight: 600;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            transition: all 0.15s ease;
        }
        .icon-btn:hover { border-color: var(--accent); color: var(--accent); }
        .menu-toggle { display: none; }

        /* Workspace Split */
        .workspace { display: flex; flex: 1; overflow: hidden; position: relative; }

        /* Sidebar */
        #sidebar {
            width: 300px;
            min-width: 300px;
            background: var(--bg-sidebar);
            border-right: 1px solid var(--border);
            overflow-y: auto;
            padding: 14px 12px 30px;
            user-select: none;
        }
        .nav-group { margin-bottom: 18px; }
        .nav-group-title {
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-subtle);
            padding: 6px 12px;
        }
        .nav-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 12px;
            border-radius: 7px;
            font-size: 0.87rem;
            color: var(--text-main);
            cursor: pointer;
            margin-bottom: 2px;
            transition: all 0.14s ease;
        }
        .nav-item.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.83rem; }
        .nav-item:hover { background: var(--bg-hover); color: var(--accent); }
        .nav-item.active {
            background: var(--bg-active);
            color: var(--accent);
            font-weight: 600;
            box-shadow: inset 3px 0 0 var(--accent);
        }
        .nav-count {
            font-size: 0.7rem;
            padding: 1px 7px;
            border-radius: 999px;
            background: var(--bg-main);
            color: var(--text-muted);
            border: 1px solid var(--border);
        }

        /* Main Scroll Content */
        #main {
            flex: 1;
            overflow-y: auto;
            padding: 34px 48px 80px;
            scroll-behavior: smooth;
        }
        .container { max-width: 1020px; margin: 0 auto; }

        /* Hero & Cards */
        .hero {
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.12), rgba(168, 85, 247, 0.10));
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 32px 34px;
            margin-bottom: 28px;
        }
        .hero h1 { font-size: 2.15rem; letter-spacing: -0.03em; margin-bottom: 10px; }
        .hero p { font-size: 1.04rem; color: var(--text-muted); line-height: 1.65; max-width: 760px; }
        .hero-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
        .btn-primary {
            background: var(--accent);
            color: #06121f;
            border: none;
            border-radius: 8px;
            padding: 10px 18px;
            font-weight: 700;
            font-size: 0.88rem;
            cursor: pointer;
            transition: transform 0.12s ease, background 0.15s ease;
        }
        .btn-primary:hover { background: var(--accent-hover); transform: translateY(-1px); color: #ffffff; }
        .btn-secondary {
            background: var(--bg-surface);
            color: var(--text-main);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 10px 16px;
            font-weight: 600;
            font-size: 0.88rem;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .btn-secondary:hover { border-color: var(--accent); color: var(--accent); }

        .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-bottom: 24px; }
        .grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-bottom: 24px; }

        .card {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px 22px;
            margin-bottom: 16px;
            transition: border-color 0.15s ease, transform 0.15s ease;
        }
        .card.clickable { cursor: pointer; }
        .card.clickable:hover { border-color: var(--accent); transform: translateY(-2px); box-shadow: var(--shadow); }
        .card-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
        .card-title { font-size: 1.05rem; font-weight: 700; color: var(--accent); }
        .card-title.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
        .card-desc { color: var(--text-muted); font-size: 0.93rem; line-height: 1.62; margin-bottom: 12px; }

        .badge {
            display: inline-flex;
            align-items: center;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .badge-blue { background: rgba(56, 189, 248, 0.14); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.3); }
        .badge-green { background: rgba(16, 185, 129, 0.14); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.3); }
        .badge-purple { background: rgba(168, 85, 247, 0.14); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.3); }
        .badge-amber { background: rgba(245, 158, 11, 0.14); color: #f59e0b; border: 1px solid rgba(245, 158, 11, 0.3); }
        .badge-rose { background: rgba(244, 63, 94, 0.14); color: #fb7185; border: 1px solid rgba(244, 63, 94, 0.3); }

        .section-heading {
            font-size: 1.25rem;
            font-weight: 700;
            margin: 26px 0 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .doc-header {
            padding-bottom: 18px;
            margin-bottom: 24px;
            border-bottom: 1px solid var(--border);
        }
        .doc-header h2 { font-size: 1.95rem; letter-spacing: -0.02em; margin-bottom: 8px; }
        .doc-header p { color: var(--text-muted); font-size: 1.02rem; line-height: 1.6; }

        /* Syntax Highlighted Code Blocks */
        .code-box { position: relative; margin-top: 8px; }
        pre {
            background: var(--bg-code);
            color: #e2e8f0;
            padding: 16px 18px;
            border-radius: 10px;
            border: 1px solid var(--border);
            overflow-x: auto;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 0.87rem;
            line-height: 1.58;
        }
        .copy-btn {
            position: absolute;
            top: 8px;
            right: 8px;
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid #334155;
            color: #cbd5e1;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.74rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s;
        }
        .copy-btn:hover { border-color: #38bdf8; color: #ffffff; }
        .copy-btn.copied { border-color: #10b981; color: #34d399; }
        .tok-kw { color: var(--kw-color); font-weight: 600; }
        .tok-ty { color: var(--ty-color); }
        .tok-str { color: var(--str-color); }
        .tok-num { color: var(--num-color); }
        .tok-cmt { color: var(--cmt-color); font-style: italic; }
        .tok-prep { color: var(--prep-color); }

        /* Pipeline Explorer */
        .pipeline-bar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            margin: 16px 0;
        }
        .pipe-node {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            padding: 10px 14px;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 600;
            font-size: 0.85rem;
            transition: all 0.15s;
        }
        .pipe-node:hover { border-color: var(--accent); color: var(--accent); }
        .pipe-node.active { background: var(--bg-active); border-color: var(--accent); color: var(--accent); }
        .pipe-arrow { color: var(--text-subtle); font-weight: bold; }

        /* Interactive Playground & CLI Builder */
        .split-pane { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
        .editor-area {
            width: 100%;
            min-height: 290px;
            background: var(--bg-code);
            color: #e2e8f0;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 14px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 0.87rem;
            line-height: 1.55;
            resize: vertical;
            outline: none;
        }
        .editor-area:focus { border-color: var(--accent); }
        .tab-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
        .tab-btn {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            color: var(--text-muted);
            padding: 6px 12px;
            border-radius: 7px;
            font-size: 0.8rem;
            font-weight: 600;
            cursor: pointer;
        }
        .tab-btn.active { background: var(--bg-active); border-color: var(--accent); color: var(--accent); }

        .chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
        .chip {
            padding: 6px 12px;
            border-radius: 999px;
            background: var(--bg-surface);
            border: 1px solid var(--border);
            color: var(--text-muted);
            font-size: 0.8rem;
            font-weight: 600;
            cursor: pointer;
        }
        .chip.active { background: var(--bg-active); border-color: var(--accent); color: var(--accent); }

        .table-wrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
        th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }
        th { color: var(--text-muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.05em; }
        code.inline {
            background: rgba(56, 189, 248, 0.12);
            color: var(--accent);
            padding: 2px 6px;
            border-radius: 5px;
            font-family: ui-monospace, monospace;
            font-size: 0.84em;
        }

        .pager {
            display: flex;
            justify-content: space-between;
            margin-top: 32px;
            padding-top: 20px;
            border-top: 1px solid var(--border);
        }

        @media (max-width: 920px) {
            .grid-2, .grid-3, .split-pane { grid-template-columns: 1fr; }
            .menu-toggle { display: inline-flex; }
            .breadcrumbs { display: none; }
            .search-trigger { width: 175px; }
            #sidebar {
                position: absolute;
                top: 0;
                left: 0;
                bottom: 0;
                z-index: 40;
                transform: translateX(-100%);
                transition: transform 0.2s ease;
            }
            #sidebar.open { transform: translateX(0); box-shadow: var(--shadow); }
            #main { padding: 24px 18px 60px; }
        }
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-left">
            <button class="icon-btn menu-toggle" id="menuToggle" type="button">☰ Menu</button>
            <div class="brand" data-nav="home">
                <span>⚡ GPX Docs</span>
                <span class="brand-pill" id="versionPill">v0.9.1</span>
            </div>
            <div class="breadcrumbs" id="breadcrumbs">Home</div>
        </div>
        <div class="topbar-actions">
            <div class="search-trigger">
                <span>🔍</span>
                <input type="text" id="searchInput" placeholder="Search functions, E005, --reg..." autocomplete="off">
                <span class="kbd-hint">/</span>
            </div>
            <button class="icon-btn" id="themeToggle" type="button">☀️ Light</button>
        </div>
    </header>

    <div class="workspace">
        <aside id="sidebar"></aside>
        <main id="main">
            <div class="container" id="content"></div>
        </main>
    </div>

    <script type="application/json" id="catalog-data">
__CATALOG_JSON__
    </script>

    <script>
        const catalog = JSON.parse(document.getElementById("catalog-data").textContent);

        let state = {
            view: "home",
            target: "home",
            cliCat: "All",
            libCat: "All",
            errQuery: "",
            pipeIdx: 0,
            presetId: "hello",
            labTab: "vm",
            builderFile: "examples/03_fibonacci.gpx",
            builderTarget: "c",
            builderFlags: ["--run"],
            customCode: catalog.presets[0].code
        };

        const PIPELINE_STAGES = [
            {
                name: "1. Preprocessor",
                flag: "-I <dir>",
                summary: "Resolves #include <header.gpx>, #pragma once guards, and search paths across standard libraries and VEGA BSP.",
                sample: '#include <io.gpx>\n#include <math.gpx>\n// Expands headers cleanly with cycle guards'
            },
            {
                name: "2. Lexer",
                flag: "--tokens",
                summary: "Scans characters into exact Token objects carrying keyword, numeric, string/char, and line/column metadata.",
                sample: "Token(FN, 'fn', L1:C1)\nToken(IDENT, 'main', L1:C4)\nToken(ARROW, '->', L1:C11)\nToken(IDENT, 'int', L1:C14)"
            },
            {
                name: "3. Parser & Monomorphizer",
                flag: "--ast",
                summary: "Builds an Abstract Syntax Tree supporting OOP receivers, interfaces, operator overloads, and instantiates generic templates like Pair<int, string>.",
                sample: "FunctionDecl: main -> int\n  VarDecl: sum = BinaryOp('+', 10, 32)\n  ReturnStmt: sum"
            },
            {
                name: "4. Semantic Analyzer",
                flag: "--check",
                summary: "Performs lexical scope checks, pub/priv enforcement, interface contract verification, error[E001-E044] diagnostics, and Levenshtein 'Did you mean?' typo hints.",
                sample: "[SEMANTIC ERROR] error[E005]: Call to undefined function 'prnt'. Did you mean 'print'?"
            },
            {
                name: "5. TAC IR & Optimizer",
                flag: "--ir --opt",
                summary: "Lowers AST to target-agnostic Three-Address Code (TAC) IR and runs constant folding, algebraic simplification, and dead-code elimination.",
                sample: "// Before --opt: t0 = 10 + 32; sum = t0;\n// After  --opt: sum = 42;"
            },
            {
                name: "6. VM / C / RV32IM / WASM",
                flag: "--run | -o | --reg | --target wasm",
                summary: "Runs instantly inside the IR VM (with --debug time-travel rewind), compiles native binaries via GCC/Clang, simulates RV32IM hardware (--reg/--mem), or emits W3C .wasm binaries.",
                sample: "gpx app.gpx --run           -> instant VM\ngpx app.gpx -o app.exe      -> native C binary\ngpx app.gpx --reg           -> RISC-V telemetry"
            }
        ];

        function escapeHtml(str) {
            if (str === undefined || str === null) return "";
            return String(str)
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;")
                .replace(/'/g, "&#39;");
        }

        function formatProse(str) {
            let safe = escapeHtml(str);
            safe = safe.replace(/`([^`]+)`/g, '<code class="inline">$1</code>');
            safe = safe.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
            return safe;
        }

        function highlightGpx(code) {
            const escaped = escapeHtml(code);
            return escaped.split("\n").map((line) => {
                const trim = line.trimStart();
                if (trim.startsWith("//")) {
                    return `<span class="tok-cmt">${line}</span>`;
                }
                if (trim.startsWith("#")) {
                    return `<span class="tok-prep">${line}</span>`;
                }
                let idxComment = line.indexOf("//");
                let body = idxComment >= 0 ? line.slice(0, idxComment) : line;
                let tail = idxComment >= 0 ? `<span class="tok-cmt">${line.slice(idxComment)}</span>` : "";

                // Tokenize safely outside HTML tags using a single-pass regex
                const tokenRegex = /(&quot;(?:\\&quot;|\\\\|\\.|(?!&quot;).)*?&quot;|&#39;(?:\\.|(?!&#39;).)*?&#39;|\b(?:fn|let|const|return|if|else|while|do|for|in|repeat|struct|union|enum|interface|implements|pub|priv|true|false|null|sizeof|as|break|continue|import|from|switch|case|default|when|and|or|not)\b|\b(?:int|long|float|double|bool|char|string|void|byte|short|Self)\b|\b\d+(?:\.\d+)?\b)/g;
                const highlightedBody = body.replace(tokenRegex, (match) => {
                    if (match.startsWith("&quot;") || match.startsWith("&#39;")) {
                        return `<span class="tok-str">${match}</span>`;
                    }
                    if (/^\d/.test(match)) {
                        return `<span class="tok-num">${match}</span>`;
                    }
                    if (/^(int|long|float|double|bool|char|string|void|byte|short|Self)$/.test(match)) {
                        return `<span class="tok-ty">${match}</span>`;
                    }
                    return `<span class="tok-kw">${match}</span>`;
                });
                return highlightedBody + tail;
            }).join("\n");
        }

        function renderCodeBlock(code, lang = "gpx") {
            const content = lang === "gpx" ? highlightGpx(code) : escapeHtml(code);
            return `
                <div class="code-box">
                    <button class="copy-btn" type="button" data-copy="${escapeHtml(code)}">Copy</button>
                    <pre>${content}</pre>
                </div>
            `;
        }

        function fallbackCopy(text) {
            const ta = document.createElement("textarea");
            ta.value = text;
            ta.style.position = "fixed";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand("copy"); } catch (e) {}
            document.body.removeChild(ta);
        }

        function performCopy(btn, text) {
            const onDone = () => {
                const orig = btn.innerText;
                btn.innerText = "Copied!";
                btn.classList.add("copied");
                setTimeout(() => {
                    btn.innerText = orig;
                    btn.classList.remove("copied");
                }, 1400);
            };
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(text).then(onDone).catch(() => { fallbackCopy(text); onDone(); });
            } else {
                fallbackCopy(text);
                onDone();
            }
        }

        function renderSidebar() {
            const sidebar = document.getElementById("sidebar");
            const navItem = (view, target, label, extraClass = "", badge = "") => {
                const active = (state.view === view && state.target === target) ? "active" : "";
                const countHtml = badge ? `<span class="nav-count">${escapeHtml(badge)}</span>` : "";
                return `<div class="nav-item ${extraClass} ${active}" data-view="${escapeHtml(view)}" data-target="${escapeHtml(target)}"><span>${escapeHtml(label)}</span>${countHtml}</div>`;
            };

            let html = `<div class="nav-group"><div class="nav-group-title">Interactive Hub</div>`;
            html += navItem("home", "home", "🏠 Welcome & Overview");
            html += navItem("lab", "lab", "🧪 Interactive GPX Lab");
            html += navItem("cli", "cli", "🛠️ CLI Builder & Flags", "", String(catalog.cli_flags.length));
            html += navItem("errors", "errors", "🚨 Error Codes (E001–E044)", "", String(catalog.error_codes.length));
            html += `</div>`;

            html += `<div class="nav-group"><div class="nav-group-title">Step-by-Step Guides</div>`;
            for (const [gKey, gData] of Object.entries(catalog.guides)) {
                html += navItem("guide", gKey, gData.title);
            }
            html += `</div>`;

            const libCats = ["Core & System", "Utilities & Formats", "DSA & Collections", "Creative & Embedded"];
            for (const cat of libCats) {
                const libsInCat = Object.entries(catalog.libraries).filter(([, ld]) => (ld.category || "Core & System") === cat);
                if (libsInCat.length === 0) continue;
                html += `<div class="nav-group"><div class="nav-group-title">${escapeHtml(cat)}</div>`;
                for (const [libKey, libData] of libsInCat) {
                    const total = (libData.functions ? libData.functions.length : 0) + (libData.structs ? libData.structs.length : 0);
                    html += navItem("lib", libKey, libKey, "mono", String(total));
                }
                html += `</div>`;
            }

            sidebar.innerHTML = html;
        }

        function renderHome() {
            document.getElementById("breadcrumbs").textContent = "Home / Welcome";
            const stage = PIPELINE_STAGES[state.pipeIdx];
            const libCount = Object.keys(catalog.libraries).length;

            let pipeHtml = `<div class="pipeline-bar">`;
            PIPELINE_STAGES.forEach((s, idx) => {
                pipeHtml += `<div class="pipe-node ${idx === state.pipeIdx ? "active" : ""}" data-pipe="${idx}">${escapeHtml(s.name)}</div>`;
                if (idx < PIPELINE_STAGES.length - 1) pipeHtml += `<span class="pipe-arrow">→</span>`;
            });
            pipeHtml += `</div>`;

            return `
                <div class="hero">
                    <span class="badge badge-blue" style="margin-bottom: 12px;">GPX v${escapeHtml(catalog.version)} • Open Source (MIT)</span>
                    <h1>Guided Programming eXperience</h1>
                    <p>
                        A fast, statically-typed systems language built for clarity from <b>Hello World</b> to <b>RISC-V bare-metal firmware</b>.
                        Inspect every compilation stage, debug heap memory forward and backward in time, or compile standalone native binaries with zero guesswork.
                    </p>
                    <div class="hero-actions">
                        <button class="btn-primary" type="button" data-view="guide" data-target="quickstart">⚡ Start 60s Quickstart</button>
                        <button class="btn-secondary" type="button" data-view="lab" data-target="lab">🧪 Open Interactive Lab</button>
                        <button class="btn-secondary" type="button" data-view="cli" data-target="cli">🛠️ Build CLI Command</button>
                        <button class="btn-secondary" type="button" data-view="errors" data-target="errors">🚨 Error Reference</button>
                    </div>
                </div>

                <div class="section-heading">⚙️ Interactive Compiler Pipeline Explorer</div>
                <div class="card">
                    <div class="card-desc">Click any stage below to see how GPX transforms your code and which CLI flag exposes it:</div>
                    ${pipeHtml}
                    <div class="card" style="background: var(--bg-main); margin-top: 12px; margin-bottom: 0;">
                        <div class="card-header">
                            <span class="card-title">${escapeHtml(stage.name)}</span>
                            <code class="inline">gpx file.gpx ${escapeHtml(stage.flag)}</code>
                        </div>
                        <div class="card-desc">${escapeHtml(stage.summary)}</div>
                        ${renderCodeBlock(stage.sample, "text")}
                    </div>
                </div>

                <div class="section-heading">🗺️ Learning Path & Reference Cards</div>
                <div class="grid-3">
                    <div class="card clickable" data-view="guide" data-target="basics">
                        <div class="card-header"><span class="card-title">Syntax & Loops</span><span class="badge badge-green">Lesson 2</span></div>
                        <div class="card-desc">Learn <code>let</code>/<code>const</code>, numeric & pointer types, range loops (<code>0..10</code>), and <code>repeat</code>.</div>
                    </div>
                    <div class="card clickable" data-view="guide" data-target="oop">
                        <div class="card-header"><span class="card-title">OOP & Operators</span><span class="badge badge-purple">Lesson 3</span></div>
                        <div class="card-desc">Build encapsulated structs with <code>pub</code>/<code>priv</code>, interfaces, receivers, and operator overloading.</div>
                    </div>
                    <div class="card clickable" data-view="lib" data-target="<io.gpx>">
                        <div class="card-header"><span class="card-title">${libCount} Stdlib Modules</span><span class="badge badge-blue">API Docs</span></div>
                        <div class="card-desc">Explore File I/O, JSON, DateTime, DSA containers, Quicksort, 2D Turtle SVG, Sound Synth & VEGA BSP.</div>
                    </div>
                    <div class="card clickable" data-view="guide" data-target="modules">
                        <div class="card-header"><span class="card-title">Modules & Generics</span><span class="badge badge-purple">Lesson 4</span></div>
                        <div class="card-desc">Organize files via <code>import ... as</code> namespaces and zero-cost generic templates like <code>Pair&lt;A, B&gt;</code>.</div>
                    </div>
                    <div class="card clickable" data-view="guide" data-target="tooling">
                        <div class="card-header"><span class="card-title">Package & Linter</span><span class="badge badge-amber">Lesson 5</span></div>
                        <div class="card-desc">Scaffold packages with <code>gpx new</code>, format via <code>gpx fmt</code>, and run static checks with <code>gpx lint</code>.</div>
                    </div>
                    <div class="card clickable" data-view="guide" data-target="debugger">
                        <div class="card-header"><span class="card-title">Debugger & RISC-V</span><span class="badge badge-rose">Lesson 6</span></div>
                        <div class="card-desc">Rewind bugs with <code>--debug</code> time-travel, inspect heap allocations, and verify RV32IM telemetry.</div>
                    </div>
                </div>

                <div class="section-heading">📐 Quick Language &amp; Type Cheatsheet</div>
                <div class="card table-wrap">
                    <table>
                        <thead><tr><th>Concept</th><th>GPX Syntax</th><th>Notes / Target Representation</th></tr></thead>
                        <tbody>
                            <tr><td>Variables &amp; Constants</td><td><code class="inline">let x = 10; const PI = 3.14;</code></td><td style="color: var(--text-muted);">Type inferred automatically or annotated (<code class="inline">let x: int = 10;</code>)</td></tr>
                            <tr><td>Primitive Types</td><td><code class="inline">byte, short, int, long, float, double, bool, char, string</code></td><td style="color: var(--text-muted);">Maps cleanly to fixed-width C types (<code class="inline">int64_t</code>, <code class="inline">double</code>, <code class="inline">bool</code>)</td></tr>
                            <tr><td>Pointers &amp; Arrays</td><td><code class="inline">*T</code>, <code class="inline">&amp;var</code>, <code class="inline">ptr-&gt;field</code>, <code class="inline">[T; N]</code></td><td style="color: var(--text-muted);">Explicit heap memory tracked for leaks &amp; UAF in <code class="inline">--run</code> / <code class="inline">--debug</code></td></tr>
                            <tr><td>Loops &amp; Branches</td><td><code class="inline">if / else if / else</code>, <code class="inline">for i in 0..N</code>, <code class="inline">repeat N</code>, <code class="inline">while</code></td><td style="color: var(--text-muted);">Supports friendly aliases (<code class="inline">and</code>, <code class="inline">or</code>, <code class="inline">not</code>, <code class="inline">when</code>)</td></tr>
                            <tr><td>Structs &amp; OOP</td><td><code class="inline">struct S implements I { pub f: T }</code></td><td style="color: var(--text-muted);">Receiver methods <code class="inline">fn (self: *S) m()</code> + operator overloading</td></tr>
                        </tbody>
                    </table>
                </div>
            `;
        }

        function jsLiveTokenize(src) {
            const re = /(\/\/[^\n]*|"(?:\\.|[^"])*"|'(?:\\.|[^'])*'|\b\d+(?:\.\d+)?\b|[A-Za-z_][A-Za-z0-9_]*|->|::|\.\.|==|!=|<=|>=|&&|\|\||[+\-*/%=<>!&|^~(){}\[\],:;.]|\S)/g;
            const kws = new Set(["fn","let","const","return","if","else","while","for","in","repeat","struct","interface","implements","pub","priv","true","false","null","sizeof","as","break","continue","import","from"]);
            const lines = [];
            let lineNo = 1;
            let lastIdx = 0;
            let m;
            let count = 0;
            while ((m = re.exec(src)) !== null && count < 80) {
                const skipped = src.slice(lastIdx, m.index);
                lineNo += (skipped.match(/\n/g) || []).length;
                lastIdx = m.index + m[0].length;
                const tok = m[0];
                if (tok.startsWith("//")) continue;
                let kind = "OP/PUNCT";
                if (kws.has(tok)) kind = "KEYWORD";
                else if (/^["']/.test(tok)) kind = "LITERAL_STR";
                else if (/^\d/.test(tok)) kind = "NUMBER";
                else if (/^[A-Za-z_]/.test(tok)) kind = "IDENT";
                lines.push(`L${String(lineNo).padEnd(2, " ")} | ${kind.padEnd(11, " ")} | ${tok}`);
                count++;
            }
            if (count === 0) return "(Type GPX code on the left to inspect its live token stream...)";
            return lines.join("\n");
        }

        function renderLab() {
            document.getElementById("breadcrumbs").textContent = "Interactive Hub / GPX Code Lab";
            const preset = catalog.presets.find(p => p.id === state.presetId) || catalog.presets[0];
            const isModified = state.customCode.trim() !== preset.code.trim();

            let outText = "";
            if (state.labTab === "tokens") {
                outText = jsLiveTokenize(state.customCode);
            } else if (state.labTab === "vm") {
                outText = isModified
                    ? `[Offline Browser Notice]\nYou edited the code snippet! Run this locally on your machine using:\n\n  $ ${preset.cli}\n\n(Live browser tokenization works automatically in the 'Tokens (--tokens)' tab!)`
                    : preset.vm_out;
            } else if (state.labTab === "ir") {
                outText = preset.ir_out;
            } else if (state.labTab === "reg") {
                outText = preset.reg_out;
            }

            const presetBtns = catalog.presets.map(p =>
                `<button class="tab-btn ${p.id === state.presetId ? "active" : ""}" type="button" data-preset="${escapeHtml(p.id)}">${escapeHtml(p.name)}</button>`
            ).join("");

            return `
                <div class="doc-header">
                    <h2>🧪 Interactive GPX Lab & Tokenizer</h2>
                    <p>Switch presets to inspect expected VM output, TAC IR, and RV32IM registers — or edit code directly to watch live lexical tokenization.</p>
                </div>

                <div class="tab-bar">${presetBtns}</div>

                <div class="split-pane">
                    <div class="card" style="margin-bottom: 0;">
                        <div class="card-header">
                            <span class="card-title">Source Editor (.gpx)</span>
                            <button class="copy-btn" style="position: static;" type="button" data-copy="${escapeHtml(state.customCode)}">Copy Source</button>
                        </div>
                        <textarea class="editor-area" id="labEditor" spellcheck="false">${escapeHtml(state.customCode)}</textarea>
                        <div style="margin-top: 10px; font-size: 0.84rem; color: var(--text-muted);">
                            Local CLI Command: <code class="inline">${escapeHtml(preset.cli)}</code>
                        </div>
                    </div>

                    <div class="card" style="margin-bottom: 0;">
                        <div class="card-header">
                            <span class="card-title">Inspection Output</span>
                            <span class="badge badge-green">Interactive View</span>
                        </div>
                        <div class="tab-bar">
                            <button class="tab-btn ${state.labTab === "vm" ? "active" : ""}" type="button" data-labtab="vm">▶ VM Output</button>
                            <button class="tab-btn ${state.labTab === "tokens" ? "active" : ""}" type="button" data-labtab="tokens">🔤 Live Tokens</button>
                            <button class="tab-btn ${state.labTab === "ir" ? "active" : ""}" type="button" data-labtab="ir">🧠 TAC IR</button>
                            <button class="tab-btn ${state.labTab === "reg" ? "active" : ""}" type="button" data-labtab="reg">🔌 RISC-V Regs</button>
                        </div>
                        <pre style="min-height: 250px;">${escapeHtml(outText)}</pre>
                    </div>
                </div>
            `;
        }

        function renderCli() {
            document.getElementById("breadcrumbs").textContent = "Interactive Hub / CLI Builder & Reference";
            const cats = ["All", "Project & Pkg", "Execution & Debug", "Inspection", "Backends", "Tooling"];
            const chips = cats.map(c => `<button class="chip ${state.cliCat === c ? "active" : ""}" type="button" data-clicat="${escapeHtml(c)}">${escapeHtml(c)}</button>`).join("");

            const builderOpts = ["--run", "--debug", "--inspect", "--ir", "--opt", "--reg", "--mem", "--save-c", "--emit"];
            const checks = builderOpts.map(f => {
                const active = state.builderFlags.includes(f);
                return `<button class="tab-btn ${active ? "active" : ""}" type="button" data-bflag="${escapeHtml(f)}">${escapeHtml(f)}</button>`;
            }).join("");

            const targetBtns = ["c", "riscv", "wasm", "wat"].map(t =>
                `<button class="tab-btn ${state.builderTarget === t ? "active" : ""}" type="button" data-btarget="${escapeHtml(t)}">--target ${escapeHtml(t)}</button>`
            ).join("");

            let cmdParts = ["gpx", state.builderFile];
            if (state.builderTarget !== "c") cmdParts.push("--target", state.builderTarget);
            cmdParts.push(...state.builderFlags);
            if (!state.builderFlags.includes("--run") && !state.builderFlags.includes("--emit") && !state.builderFlags.includes("--inspect")) {
                const ext = state.builderTarget === "wasm" ? ".wasm" : state.builderTarget === "riscv" ? ".s" : state.builderTarget === "wat" ? ".wat" : ".exe";
                cmdParts.push("-o", "app" + ext);
            }
            const cmdStr = cmdParts.join(" ");

            const rows = catalog.cli_flags
                .filter(item => state.cliCat === "All" || item.cat === state.cliCat)
                .map(item => `
                    <tr>
                        <td><code class="inline">${escapeHtml(item.flag)}</code></td>
                        <td><span class="badge badge-blue">${escapeHtml(item.cat)}</span></td>
                        <td style="color: var(--text-muted);">${escapeHtml(item.desc)}</td>
                    </tr>
                `).join("");

            return `
                <div class="doc-header">
                    <h2>🛠️ Interactive CLI Builder & Flags</h2>
                    <p>Toggle flags to construct your exact <code class="inline">gpx</code> command, or filter the complete command reference table below.</p>
                </div>

                <div class="card">
                    <div class="card-header">
                        <span class="card-title">Command Composer</span>
                        <span class="badge badge-amber">Live Builder</span>
                    </div>
                    <div style="margin-bottom: 10px; font-size: 0.84rem; color: var(--text-muted);">1. Target Architecture:</div>
                    <div class="tab-bar">${targetBtns}</div>
                    <div style="margin: 12px 0 10px; font-size: 0.84rem; color: var(--text-muted);">2. Toggle Execution / Debug / Optimization Flags:</div>
                    <div class="tab-bar">${checks}</div>
                    ${renderCodeBlock(cmdStr, "text")}
                </div>

                <div class="section-heading">All CLI Subcommands & Flags</div>
                <div class="chip-row">${chips}</div>
                <div class="card table-wrap">
                    <table>
                        <thead><tr><th>Command / Flag</th><th>Category</th><th>Behavior</th></tr></thead>
                        <tbody>${rows}</tbody>
                    </table>
                </div>
            `;
        }

        function renderErrors() {
            document.getElementById("breadcrumbs").textContent = "Interactive Hub / Error Codes";
            const q = state.errQuery.toLowerCase().trim();
            const items = catalog.error_codes.filter(e =>
                !q || e.code.toLowerCase().includes(q) || e.title.toLowerCase().includes(q) || e.err.toLowerCase().includes(q)
            );

            const cards = items.map(e => `
                <div class="card">
                    <div class="card-header">
                        <span class="card-title mono">${escapeHtml(e.code)} — ${escapeHtml(e.title)}</span>
                        <span class="badge ${e.code.startsWith("GPX") ? "badge-amber" : "badge-rose"}">${e.code.startsWith("GPX") ? "Linter" : "Semantic"}</span>
                    </div>
                    <div class="card-desc"><b>Compiler Diagnostic:</b> <code class="inline">${escapeHtml(e.err)}</code></div>
                    <div class="split-pane">
                        <div>
                            <div style="font-size: 0.78rem; font-weight: 700; color: var(--accent-rose); margin-bottom: 4px;">❌ Triggers Error</div>
                            ${renderCodeBlock(e.bad, "gpx")}
                        </div>
                        <div>
                            <div style="font-size: 0.78rem; font-weight: 700; color: var(--accent-green); margin-bottom: 4px;">✅ Corrected GPX</div>
                            ${renderCodeBlock(e.fix, "gpx")}
                        </div>
                    </div>
                </div>
            `).join("");

            return `
                <div class="doc-header">
                    <h2>🚨 Error Code & Diagnostic Encyclopedia</h2>
                    <p>Every compiler semantic error emits a searchable code (<code class="inline">E001</code>–<code class="inline">E044</code>) along with typo hints.</p>
                </div>
                <div class="card">
                    <input id="errFilterInput" type="text" value="${escapeHtml(state.errQuery)}" placeholder="Filter error code or keyword (e.g., E005, private, array, unused)..." style="width:100%; padding:10px 14px; background:var(--bg-main); border:1px solid var(--border); border-radius:8px; color:var(--text-main); outline:none;">
                </div>
                ${cards || '<div class="card"><div class="card-desc">No error codes matched your filter.</div></div>'}
            `;
        }

        function renderGuide(gKey) {
            const guideKeys = Object.keys(catalog.guides);
            const g = catalog.guides[gKey];
            if (!g) return renderHome();
            document.getElementById("breadcrumbs").textContent = `Guides / ${g.title}`;

            const idx = guideKeys.indexOf(gKey);
            const prevKey = idx > 0 ? guideKeys[idx - 1] : null;
            const nextKey = idx < guideKeys.length - 1 ? guideKeys[idx + 1] : null;

            const sectionsHtml = (g.sections || []).map(sec => `
                <div class="card">
                    <div class="card-header">
                        <span class="card-title">${formatProse(sec.heading)}</span>
                        <span class="badge badge-amber">${escapeHtml(g.badge || "Guide")}</span>
                    </div>
                    <div class="card-desc">${formatProse(sec.body)}</div>
                    ${renderCodeBlock(sec.code, "gpx")}
                </div>
            `).join("");

            return `
                <div class="doc-header">
                    <span class="badge badge-amber" style="margin-bottom: 10px;">${escapeHtml(g.badge || "Language Guide")}</span>
                    <h2>${escapeHtml(g.title)}</h2>
                    <p>${formatProse(g.subtitle || "")}</p>
                </div>
                ${sectionsHtml}
                <div class="pager">
                    <div>${prevKey ? `<button class="btn-secondary" type="button" data-view="guide" data-target="${escapeHtml(prevKey)}">← ${escapeHtml(catalog.guides[prevKey].title)}</button>` : ""}</div>
                    <div>${nextKey ? `<button class="btn-primary" type="button" data-view="guide" data-target="${escapeHtml(nextKey)}">${escapeHtml(catalog.guides[nextKey].title)} →</button>` : `<button class="btn-primary" type="button" data-view="lib" data-target="<io.gpx>">Browse Standard Library →</button>`}</div>
                </div>
            `;
        }

        function renderLib(libKey) {
            const lib = catalog.libraries[libKey];
            if (!lib) return renderHome();
            document.getElementById("breadcrumbs").textContent = `Standard Library / ${libKey}`;

            let out = `
                <div class="doc-header">
                    <span class="badge badge-blue" style="margin-bottom: 10px;">${escapeHtml(lib.category || "Standard Header")}</span>
                    <h2><span style="color: var(--accent); font-family: ui-monospace, monospace;">${escapeHtml(libKey)}</span> — ${escapeHtml(lib.title)}</h2>
                    <p>${formatProse(lib.description)}</p>
                </div>
            `;

            if (lib.example) {
                out += `
                    <div class="card">
                        <div class="card-header">
                            <span class="card-title">Runnable Example</span>
                            <span class="badge badge-green">Copy &amp; Run with --run</span>
                        </div>
                        ${renderCodeBlock(lib.example, "gpx")}
                    </div>
                `;
            }

            if (lib.interfaces && lib.interfaces.length > 0) {
                out += `<div class="section-heading">Interfaces</div>`;
                for (const iface of lib.interfaces) {
                    const ifaceCode = `interface ${iface.name} {\n  ${iface.methods.join("\n  ")}\n}`;
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title mono">${escapeHtml(iface.name)}</span>
                                <span class="badge badge-purple">Interface</span>
                            </div>
                            <div class="card-desc">${escapeHtml(iface.desc)}</div>
                            ${renderCodeBlock(ifaceCode, "gpx")}
                        </div>
                    `;
                }
            }

            if (lib.structs && lib.structs.length > 0) {
                out += `<div class="section-heading">Structs &amp; OOP Types</div>`;
                for (const st of lib.structs) {
                    const methodsStr = st.methods ? st.methods.map(m => "fn " + m).join("\n") : "";
                    const stCode = `struct ${st.name} {\n  ${st.fields ? st.fields.join("\n  ") : ""}\n}\n\n// Receiver Methods:\n${methodsStr}`;
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title mono">struct ${escapeHtml(st.name)}</span>
                                <span class="badge badge-green">Struct</span>
                            </div>
                            <div class="card-desc">${escapeHtml(st.desc)}</div>
                            ${st.constructor ? `<div style="margin-bottom: 10px; font-size: 0.88rem;"><strong>Constructor:</strong> <code class="inline">${escapeHtml(st.constructor)}</code></div>` : ""}
                            ${renderCodeBlock(stCode, "gpx")}
                        </div>
                    `;
                }
            }

            if (lib.functions && lib.functions.length > 0) {
                out += `<div class="section-heading">Functions (${lib.functions.length})</div>`;
                for (const fn of lib.functions) {
                    out += `
                        <div class="card">
                            <div class="card-header">
                                <span class="card-title mono">${escapeHtml(fn.name)}</span>
                                <span class="badge badge-blue">${escapeHtml(libKey)}</span>
                            </div>
                            <div class="card-desc">${escapeHtml(fn.desc)}</div>
                            ${renderCodeBlock(fn.sig, "gpx")}
                        </div>
                    `;
                }
            }
            return out;
        }

        function renderSearchResults(query) {
            const q = query.toLowerCase().trim();
            document.getElementById("breadcrumbs").textContent = `Search / "${query}"`;
            let matchesHtml = "";
            let count = 0;

            for (const err of catalog.error_codes) {
                if (err.code.toLowerCase().includes(q) || err.title.toLowerCase().includes(q) || err.err.toLowerCase().includes(q)) {
                    count++;
                    matchesHtml += `
                        <div class="card clickable" data-view="errors" data-target="errors">
                            <div class="card-header">
                                <span class="card-title mono">${escapeHtml(err.code)}: ${escapeHtml(err.title)}</span>
                                <span class="badge badge-rose">Diagnostic</span>
                            </div>
                            <div class="card-desc">${escapeHtml(err.err)}</div>
                        </div>
                    `;
                }
            }

            for (const flag of catalog.cli_flags) {
                if (flag.flag.toLowerCase().includes(q) || flag.desc.toLowerCase().includes(q)) {
                    count++;
                    matchesHtml += `
                        <div class="card clickable" data-view="cli" data-target="cli">
                            <div class="card-header">
                                <span class="card-title mono">gpx ${escapeHtml(flag.flag)}</span>
                                <span class="badge badge-amber">CLI Flag</span>
                            </div>
                            <div class="card-desc">${escapeHtml(flag.desc)}</div>
                        </div>
                    `;
                }
            }

            for (const [libKey, lib] of Object.entries(catalog.libraries)) {
                if (libKey.toLowerCase().includes(q) || lib.title.toLowerCase().includes(q)) {
                    count++;
                    matchesHtml += `
                        <div class="card clickable" data-view="lib" data-target="${escapeHtml(libKey)}">
                            <div class="card-header">
                                <span class="card-title mono">${escapeHtml(libKey)}</span>
                                <span class="badge badge-blue">Header</span>
                            </div>
                            <div class="card-desc">${escapeHtml(lib.title)} — ${escapeHtml(lib.description)}</div>
                        </div>
                    `;
                }
                for (const fn of (lib.functions || [])) {
                    if (fn.name.toLowerCase().includes(q) || fn.desc.toLowerCase().includes(q)) {
                        count++;
                        matchesHtml += `
                            <div class="card">
                                <div class="card-header">
                                    <span class="card-title mono">${escapeHtml(fn.name)}</span>
                                    <span class="badge badge-blue" style="cursor:pointer;" data-view="lib" data-target="${escapeHtml(libKey)}">${escapeHtml(libKey)}</span>
                                </div>
                                <div class="card-desc">${escapeHtml(fn.desc)}</div>
                                ${renderCodeBlock(fn.sig, "gpx")}
                            </div>
                        `;
                    }
                }
                for (const st of (lib.structs || [])) {
                    if (st.name.toLowerCase().includes(q) || (st.desc && st.desc.toLowerCase().includes(q))) {
                        count++;
                        matchesHtml += `
                            <div class="card clickable" data-view="lib" data-target="${escapeHtml(libKey)}">
                                <div class="card-header">
                                    <span class="card-title mono">struct ${escapeHtml(st.name)}</span>
                                    <span class="badge badge-green">${escapeHtml(libKey)}</span>
                                </div>
                                <div class="card-desc">${escapeHtml(st.desc)}</div>
                            </div>
                        `;
                    }
                }
            }

            return `
                <div class="doc-header">
                    <h2>Search Results for <span style="color: var(--accent)">"${escapeHtml(query)}"</span></h2>
                    <p>Found ${count} match(es) across standard libraries, CLI flags, and error diagnostics.</p>
                </div>
                ${matchesHtml || '<div class="card"><div class="card-desc">No matches found. Try searching "malloc", "E005", "--reg", "JsonNode", or "sort".</div></div>'}
            `;
        }

        function renderApp(scrollReset = true) {
            renderSidebar();
            const searchVal = document.getElementById("searchInput").value.trim();
            const container = document.getElementById("content");

            if (searchVal.length > 0) {
                container.innerHTML = renderSearchResults(searchVal);
            } else if (state.view === "home") {
                container.innerHTML = renderHome();
            } else if (state.view === "lab") {
                container.innerHTML = renderLab();
            } else if (state.view === "cli") {
                container.innerHTML = renderCli();
            } else if (state.view === "errors") {
                container.innerHTML = renderErrors();
            } else if (state.view === "guide") {
                container.innerHTML = renderGuide(state.target);
            } else if (state.view === "lib") {
                container.innerHTML = renderLib(state.target);
            }

            if (scrollReset) {
                document.getElementById("main").scrollTop = 0;
            }
        }

        // Global Event Delegation
        document.addEventListener("click", (e) => {
            const copyEl = e.target.closest(".copy-btn");
            if (copyEl) {
                e.stopPropagation();
                performCopy(copyEl, copyEl.getAttribute("data-copy") || "");
                return;
            }

            const pipeEl = e.target.closest("[data-pipe]");
            if (pipeEl) {
                state.pipeIdx = parseInt(pipeEl.getAttribute("data-pipe"), 10) || 0;
                renderApp(false);
                return;
            }

            const presetEl = e.target.closest("[data-preset]");
            if (presetEl) {
                state.presetId = presetEl.getAttribute("data-preset");
                const p = catalog.presets.find(x => x.id === state.presetId);
                if (p) state.customCode = p.code;
                renderApp(false);
                return;
            }

            const labTabEl = e.target.closest("[data-labtab]");
            if (labTabEl) {
                state.labTab = labTabEl.getAttribute("data-labtab");
                renderApp(false);
                return;
            }

            const cliCatEl = e.target.closest("[data-clicat]");
            if (cliCatEl) {
                state.cliCat = cliCatEl.getAttribute("data-clicat");
                renderApp(false);
                return;
            }

            const bTargetEl = e.target.closest("[data-btarget]");
            if (bTargetEl) {
                state.builderTarget = bTargetEl.getAttribute("data-btarget");
                renderApp(false);
                return;
            }

            const bFlagEl = e.target.closest("[data-bflag]");
            if (bFlagEl) {
                const f = bFlagEl.getAttribute("data-bflag");
                const idx = state.builderFlags.indexOf(f);
                if (idx >= 0) state.builderFlags.splice(idx, 1);
                else state.builderFlags.push(f);
                renderApp(false);
                return;
            }

            const navEl = e.target.closest("[data-view], [data-nav]");
            if (navEl) {
                const v = navEl.getAttribute("data-view") || navEl.getAttribute("data-nav");
                const t = navEl.getAttribute("data-target") || v;
                document.getElementById("searchInput").value = "";
                state.view = v;
                state.target = t;
                document.getElementById("sidebar").classList.remove("open");
                renderApp(true);
            }
        });

        document.addEventListener("input", (e) => {
            if (e.target.id === "searchInput") {
                renderApp(true);
            } else if (e.target.id === "labEditor") {
                state.customCode = e.target.value;
                if (state.labTab === "tokens") {
                    const pre = document.querySelector("#content .split-pane pre");
                    if (pre) pre.textContent = jsLiveTokenize(state.customCode);
                }
            } else if (e.target.id === "errFilterInput") {
                const cursor = e.target.selectionStart;
                state.errQuery = e.target.value;
                renderApp(false);
                const el = document.getElementById("errFilterInput");
                if (el) { el.focus(); el.setSelectionRange(cursor, cursor); }
            }
        });

        document.getElementById("menuToggle").addEventListener("click", () => {
            document.getElementById("sidebar").classList.toggle("open");
        });

        // Theme persistence
        const themeBtn = document.getElementById("themeToggle");
        function applyTheme(theme) {
            if (theme === "light") {
                document.body.classList.add("light-theme");
                themeBtn.textContent = "🌙 Dark";
            } else {
                document.body.classList.remove("light-theme");
                themeBtn.textContent = "☀️ Light";
            }
            try { localStorage.setItem("gpx_docs_theme", theme); } catch (e) {}
        }
        themeBtn.addEventListener("click", () => {
            applyTheme(document.body.classList.contains("light-theme") ? "dark" : "light");
        });

        // '/' or Ctrl+K shortcut to focus Search
        document.addEventListener("keydown", (e) => {
            if ((e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) {
                e.preventDefault();
                document.getElementById("searchInput").focus();
            }
        });

        window.onload = () => {
            let saved = "dark";
            try { saved = localStorage.getItem("gpx_docs_theme") || "dark"; } catch (e) {}
            applyTheme(saved);
            renderApp(true);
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

    # ------------------------------------------------------------------
    # React documentation site (prebuilt static export, no repeat builds)
    # ------------------------------------------------------------------

    @classmethod
    def is_static_site(cls, directory: Path) -> bool:
        """True when *directory* contains an exported Next.js site."""
        return (
            directory.is_dir()
            and (directory / "index.html").is_file()
            and (directory / "_next").is_dir()
        )

    @classmethod
    def find_project_docs(cls, project_dir: Path) -> Optional[Path]:
        """Locate a documentation bundle copied next to a user project."""
        candidate = project_dir / "docs"
        return candidate if cls.is_static_site(candidate) else None

    @classmethod
    def find_site_dir(cls, repo_root: Path) -> Optional[Path]:
        """Locate the docs-site sources inside a GPX source checkout."""
        site = repo_root / "docs-site"
        return site if (site / "package.json").is_file() else None

    @classmethod
    def _newest_source_mtime(cls, site_dir: Path, repo_root: Path) -> float:
        sources = [
            site_dir / "src",
            site_dir / "public",
            site_dir / "scripts",
            site_dir / "package.json",
            site_dir / "package-lock.json",
            site_dir / "next.config.js",
            site_dir / "tailwind.config.ts",
            site_dir / "tsconfig.json",
            repo_root / "docs",
            repo_root / "CONTRIBUTING.md",
        ]
        skip = {"node_modules", ".next", "out", ".git", "__pycache__"}
        newest = 0.0
        for base in sources:
            if not base.exists():
                continue
            if base.is_file():
                try:
                    newest = max(newest, base.stat().st_mtime)
                except OSError:
                    pass
                continue
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if d not in skip]
                for name in filenames:
                    try:
                        newest = max(newest, (Path(dirpath) / name).stat().st_mtime)
                    except OSError:
                        pass
        return newest

    @classmethod
    def react_docs_stale(cls, site_dir: Path, repo_root: Path) -> bool:
        index_file = site_dir / "out" / "index.html"
        if not index_file.is_file():
            return True
        try:
            built_at = index_file.stat().st_mtime
        except OSError:
            return True
        return cls._newest_source_mtime(site_dir, repo_root) > built_at

    @classmethod
    def build_react_docs(cls, site_dir: Path, repo_root: Path) -> Optional[Path]:
        """Build the React docs exactly once; reused until sources change."""
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if not npm:
            print("[ERROR] npm was not found on PATH. Install Node.js to build the React docs.",
                  file=sys.stderr)
            return None

        if not (site_dir / "node_modules").is_dir():
            print("[docs] Installing documentation dependencies (one-time)...")
            install = subprocess.run(
                f'"{npm}" install --no-audit --no-fund',
                shell=True,
                cwd=str(site_dir),
            )
            if install.returncode != 0:
                print("[ERROR] npm install failed. Run it manually inside docs-site/.",
                      file=sys.stderr)
                return None

        print("[docs] Building React documentation (one-time)...")
        result = subprocess.run(f'"{npm}" run build', shell=True, cwd=str(site_dir))
        if result.returncode != 0:
            print("[ERROR] Documentation build failed.", file=sys.stderr)
            return None

        out_dir = site_dir / "out"
        if not cls.is_static_site(out_dir):
            print("[ERROR] Build finished but docs-site/out was not found.", file=sys.stderr)
            return None
        print(f"[OK] Documentation built -> {out_dir}")
        return out_dir

    @classmethod
    def ensure_react_docs(cls, site_dir: Path, repo_root: Path,
                          force: bool = False) -> Optional[Path]:
        out_dir = site_dir / "out"
        if not force and cls.is_static_site(out_dir) and not cls.react_docs_stale(site_dir, repo_root):
            return out_dir
        return cls.build_react_docs(site_dir, repo_root)

    @classmethod
    def serve_directory(cls, directory: Path, port: int = 8080,
                        open_browser: bool = True, attempts: int = 20) -> int:
        """Serve a prebuilt static directory on a local HTTP port."""
        directory = directory.resolve()

        class QuietHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(directory), **kwargs)

            def log_message(self, format, *args):
                pass

        httpd = None
        chosen_port = port
        last_error: Optional[Exception] = None
        for candidate in range(port, port + attempts):
            try:
                httpd = http.server.ThreadingHTTPServer(("127.0.0.1", candidate), QuietHandler)
                chosen_port = candidate
                break
            except OSError as exc:
                last_error = exc

        if httpd is None:
            print(f"[ERROR] Could not bind a docs server port in range "
                  f"{port}-{port + attempts - 1}: {last_error}", file=sys.stderr)
            return 1

        url = f"http://127.0.0.1:{chosen_port}/"
        print("=" * 68)
        print(f"  GPX Offline Documentation running at: {url}")
        print("  Serving prebuilt static files - no recompilation needed.")
        print("  Press Ctrl+C to stop the server.")
        print("=" * 68)

        if open_browser:
            try:
                webbrowser.open(url)
            except Exception:
                pass

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[OK] GPX Documentation Server stopped.")
        finally:
            httpd.server_close()
        return 0

    @classmethod
    def serve_react_docs(cls, repo_root: Path, project_dir: Optional[Path] = None,
                         port: int = 8080, open_browser: bool = True,
                         force: bool = False) -> int:
        """Serve bundled project docs, else the repo's prebuilt React docs."""
        project_dir = project_dir or Path.cwd()

        bundled = cls.find_project_docs(project_dir)
        if bundled is not None:
            print(f"[docs] Using bundled offline documentation: {bundled}")
            return cls.serve_directory(bundled, port=port, open_browser=open_browser)

        site_dir = cls.find_site_dir(repo_root)
        if site_dir is not None:
            out_dir = cls.ensure_react_docs(site_dir, repo_root, force=force)
            if out_dir is not None:
                return cls.serve_directory(out_dir, port=port, open_browser=open_browser)
            print("[docs] Falling back to the legacy documentation bundle...")

        legacy_dir = repo_root / "docs" / "offline"
        cls.serve(legacy_dir, port=port)
        return 0

    @classmethod
    def build_docs_bundle(cls, repo_root: Path,
                          output_dir: Optional[Path] = None) -> int:
        """Explicitly build the React docs (or legacy fallback) and optionally copy."""
        site_dir = cls.find_site_dir(repo_root)
        if site_dir is not None:
            out_dir = cls.build_react_docs(site_dir, repo_root)
            if out_dir is None:
                return 1
            if output_dir is not None:
                shutil.copytree(out_dir, output_dir, dirs_exist_ok=True)
                print(f"[OK] Copied documentation bundle -> {output_dir.resolve()}")
            return 0

        legacy_dir = output_dir or (repo_root / "docs" / "offline")
        cls.generate_html_bundle(legacy_dir)
        return 0
