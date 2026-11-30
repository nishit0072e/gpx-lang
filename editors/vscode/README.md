# GPX Language Support for VS Code & Antigravity IDE

Official extension package for **GPX (Guided Programming eXperience)** providing syntax highlighting, brackets & indentation configuration, and code snippets.

---

## Package

- **VSIX Package:** [`gpx-lang-0.9.1.vsix`](gpx-lang-0.9.1.vsix)
- **Source Code:** [`gpx-lang/`](gpx-lang/)

---

## Installation

### Method 1: Command Line (CLI)

```bash
# For VS Code:
code --install-extension gpx-lang-0.9.1.vsix

# For Antigravity IDE:
antigravity-ide --install-extension gpx-lang-0.9.1.vsix
```

### Method 2: Graphical Interface (UI)

1. Open **VS Code** or **Antigravity IDE**.
2. Press `Ctrl+Shift+X` (or click the **Extensions** icon on the sidebar).
3. Click the `...` menu (Views and More Actions) in the top-right corner of the Extensions pane.
4. Select **Install from VSIX...**.
5. Select `gpx-lang-0.9.1.vsix` and click **Install**.

---

## Features

- **Rich Syntax Highlighting:** Supports all GPX keywords (`let`, `fn`, `struct`, `union`, `if`, `else`, `while`, `do`, `for`, `in`, `return`, `sizeof`), preprocessor directives (`#include`, `#pragma`), legacy primitive types (`int`, `float`, `double`, `bool`, etc.), pointer types (`*T`, `**T`), fixed-size array types (`[T; N]`), escape sequences, and `printf` format placeholders (`%d`, `%f`, `%p`, etc.).
- **Dynamic Memory Management:** Highlighting and support for standard memory header `<memory.gpx>` and functions (`malloc`, `calloc`, `realloc`, `free`, `memcpy`, `memset`, `memcmp`).
- **String Library Functions:** Highlighting for all standard string built-ins (`strlen`, `substr`, `str_concat`, `str_contains`, `str_to_upper`, `str_trim`, `str_replace`, etc.).
- **Pointers & Memory Operators:** Highlighting for `&`, `*`, `->`, `sizeof`, and range `..`.
- **Arrays & Indexing:** Highlighting for `[T; N]`, array literals `[elem1, elem2]`, and element indexing `arr[i]`.
- **Code Snippets:** Auto-completion for functions, structs, unions, loops, arrays, and printf templates.
