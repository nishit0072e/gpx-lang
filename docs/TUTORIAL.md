# 10-Minute Beginner Tutorial: Getting Started with GPX

Welcome to **GPX (Guided Programming eXperience)**! GPX is a modern, statically-typed systems programming language engineered for high performance, embedded microcontrollers (like RISC-V), WebAssembly, and systems software — while keeping syntax intuitive and approachable.

Whether you are building your first CLI tool, exploring data structures, or compiling native binaries, this guide will get you up and running in 10 minutes.

---

## 1. The 60-Second "Hello, World!"

Create a file named `hello.gpx`:

```gpx
fn main() -> int {
    print("Hello, GPX World!");
    return 0;
}
```

> **Note:** `print(...)` is built right into GPX and supports strings, integers, floats, booleans, and multiple comma-separated arguments (printing a newline automatically). For C-style format strings without auto-newlines, use `printf(...)`.

You can run your program in three different ways:

### Option A: Instant Run via Virtual Machine (Fastest for Development)
```bash
gpx hello.gpx --run
```
Output:
```
Hello, GPX World!
[Program returned: 0]
```

### Option B: Compile to a Native Executable
```bash
gpx hello.gpx -o hello.exe
./hello.exe
```

### Option C: Launch the Interactive REPL
```bash
gpx
```
```
gpx> print("Welcome to GPX!");
Welcome to GPX!
gpx> 21 * 2;
=> 42 [int]
```

---

## 2. Variables and Basic Types

GPX features static type safety with automatic type inference:

```gpx
fn main() -> int {
    // Variable declaration with type inference
    let age = 25;                  // int
    let score = 98.5;              // double
    let name = "Alex";             // string
    let is_active = true;          // bool

    // Explicit type annotation
    let count: int = 100;
    const PI: double = 3.14159;    // Immutable constant

    print("Name:", name, "| Age:", age, "| Active:", is_active);
    return 0;
}
```

---

## 3. Control Flow

### Conditionals (`if` / `else if` / `else`)
```gpx
fn main() -> int {
    let score = 85;

    if score >= 90 {
        print("Grade: A");
    } else if score >= 80 {
        print("Grade: B");
    } else {
        print("Grade: C");
    }
    return 0;
}
```

### Loops
GPX supports `for .. in ..`, `while`, `repeat`, and C-style `for` loops:

```gpx
fn main() -> int {
    // Range-based for loop
    for i in 0..5 {
        printf("%d ", i);
    }
    print("");

    // While loop
    let n = 3;
    while n > 0 {
        print(n);
        n = n - 1;
    }

    // Repeat loop (beginner-friendly fixed iteration)
    repeat 3 {
        print("Echo!");
    }
    return 0;
}
```

---

## 4. Functions

Functions are declared with `fn` and support parameters and explicit return types:

```gpx
fn add(a: int, b: int) -> int {
    return a + b;
}

fn greet(name: string) {
    print("Welcome,", name);
}

fn main() -> int {
    let result = add(15, 27);
    print("Result:", result); // 42
    greet("Dev");
    return 0;
}
```

---

## 5. Structs & Object-Oriented Programming

GPX pairs lightweight C-style structs with modern OOP ergonomics: receiver methods, `pub`/`priv` visibility, interfaces (`implements`), and operator overloading (`+`, `==`, etc.).

```gpx
struct Vector2D {
    pub x: int,
    pub y: int
}

fn (self: Vector2D) get_x() -> int {
    return self.x;
}

// Operator Overloading for '+'
fn (self: Vector2D) + (other: Vector2D) -> Vector2D {
    return Vector2D {
        x: self.x + other.x,
        y: self.y + other.y
    };
}

fn main() -> int {
    let v1 = Vector2D { x: 10, y: 20 };
    let v2 = Vector2D { x: 5,  y: 15 };

    let v3 = v1 + v2; // Calls overloaded operator '+'
    print("v3.x =", v3.get_x(), "| v3.y =", v3.y); // v3.x = 15 | v3.y = 35
    return 0;
}
```

---

## 6. Standard Libraries

GPX ships with 23 built-in standard headers that require zero external dependencies:

| Header | Description | Key Functions / Types |
|---|---|---|
| `<io.gpx>` | File streams & quick I/O | `fopen`, `read_file`, `write_file`, `file_exists` |
| `<math.gpx>` | Mathematical utilities | `sqrt`, `pow`, `abs`, `sin`, `cos`, `min`, `max` |
| `<fs.gpx>` | High-level file system & `File` wrapper | `fs_read_text`, `fs_write_text`, `fs_exists`, `fs_remove` |
| `<json.gpx>` | Lightweight JSON AST & serializer | `JsonNode::new_object`, `add_property`, `to_string` |
| `<datetime.gpx>` | Date/time formatting & calendar helpers | `DateTime::from_timestamp`, `format`, `is_leap_year` |
| `<list.gpx>` | Dynamic resizable array | `list_create`, `list_push`, `list_pop`, `list_get` |
| `<hashmap.gpx>` | Associative hash table | `map_create`, `map_put`, `map_get`, `map_has` |

### File System Example (`<fs.gpx>`)
```gpx
#include <fs.gpx>

fn main() -> int {
    fs_write_text("data.txt", "Hello from GPX File System!");

    if fs_exists("data.txt") == 1 {
        let content = fs_read_text("data.txt");
        print(content);
        fs_remove("data.txt");
    }
    return 0;
}
```

---

## 7. Built-In Developer Tooling

GPX ships an integrated developer toolchain out of the box:

### Project Scaffolding & Package Manager
```bash
gpx new my_app
cd my_app
gpx pkg run
gpx pkg test
```

### Code Formatter & Static Linter
```bash
gpx fmt src/main.gpx
gpx lint src/main.gpx
```

### Offline Documentation Engine
Search symbols from your terminal or launch the standalone local web docs browser:
```bash
# Terminal symbol search
gpx doc fs_read_text

# Launch local offline browser portal
gpx doc --serve
```

### Time-Travel Step Debugger
Launch the interactive visual memory and instruction inspector:
```bash
gpx hello.gpx --debug
```

### RISC-V Register Map Simulation
Simulate execution on a 32-bit RISC-V (`RV32IM` / `THEJAS32`) core before flashing hardware:
```bash
gpx hello.gpx --reg
```

---

## 8. Where to Go Next

- **CLI Reference**: [CLI Guide](cli-guide.md)
- **Full Language Spec**: [Language Specification](language-spec.md)
- **Interactive Shell**: [REPL & Debugger Guide](repl-guide.md)
- **Contribute to GPX**: [Contributing Guidelines](../CONTRIBUTING.md)
- **Explore Examples**: Browse [examples/](../examples/) for 48+ working programs covering OOP, DSA, WebAssembly, 8-bit audio synthesis, turtle graphics, and RISC-V.
