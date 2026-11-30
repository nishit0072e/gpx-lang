# Contributing to GPX

Thank you for your interest in contributing to **GPX (Guided Programming eXperience)**! We welcome contributions from developers, hobbyists, students, and educators.

---

## 🛠️ Development Setup

GPX is built with a pure Python self-contained compiler pipeline and native code generation backends.

1. **Clone the repository**:
   ```bash
   git clone https://github.com/nishit0072e/gpx-lang.git
   cd gpx-lang
   ```

2. **Verify Environment**:
   Python 3.10 or newer is required:
   ```bash
   python --version
   ```

3. **Run the Test Suite**:
   ```bash
   python -m unittest discover tests
   ```

---

## 📂 Project Organization

- `compiler/` - Lexer, Parser, AST, Semantic Analyzer, TAC IR, IR VM, Optimizers, Backends.
- `include/` & `lib/` - Standard libraries (`<io.gpx>`, `<fs.gpx>`, `<datetime.gpx>`, `<json.gpx>`, `<math.gpx>`, etc.).
- `examples/` - Demonstration programs and test cases.
- `docs/` - Documentation, architecture guides, and offline portal.
- `tests/` - Comprehensive unit and integration regression suites.

---

## 🚀 Development Workflow

### Creating a New Feature
1. Create a descriptive branch:
   ```bash
   git checkout -b feature/my-new-feature
   ```

2. Format source files before submitting:
   ```bash
   python -m compiler.main fmt examples/
   ```

3. Run static diagnostics:
   ```bash
   python -m compiler.main lint examples/
   ```

4. Ensure all unit tests pass with zero regressions:
   ```bash
   python -m unittest discover tests
   ```

---

## 💡 Code Style & Conventions

- **Language Features**: Any new syntax or standard library additions must include corresponding test cases in `tests/`.
- **Error Messages**: Always provide helpful, beginner-friendly compiler diagnostics.
- **Backends**: New intermediate representation (TAC) instructions should be handled consistently across the IR Virtual Machine and native code generator.

---

## 💬 Community & Questions

Feel free to open an Issue on GitHub for questions, bug reports, or feature discussions!
