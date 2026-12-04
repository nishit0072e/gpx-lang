import React from 'react'
import { Metadata } from 'next'
import Link from 'next/link'
import { BookOpen, Terminal, Zap, Code2, Play, Download } from 'lucide-react'

export const metadata: Metadata = {
  title: '10-Minute Tutorial',
  description: 'Hands-on beginner tutorial for GPX: variables, control flow, functions, structs, standard libraries, and more.',
}

const sections = [
  {
    id: 'hello-world',
    title: 'The 60-Second "Hello, World!"',
    content: (
      <>
        <p>Create a file named <code className="code-inline">hello.gpx</code>:</p>
        <pre><code>{`fn main() -> int {
    print("Hello, GPX World!");
    return 0;
}`}</code></pre>
        <p><strong>Note:</strong> <code className="code-inline">print(...)</code> is built right into GPX and supports strings, integers, floats, booleans, and multiple comma-separated arguments (printing a newline automatically). For C-style format strings without auto-newlines, use <code className="code-inline">printf(...)</code>.</p>
        <h3>Option A: Instant Run via Virtual Machine (Fastest for Development)</h3>
        <pre><code>{`gpx hello.gpx --run`}</code></pre>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4"><code className="text-[var(--text-muted)]">{`Hello, GPX World!
[Program returned: 0]`}</code></pre>
        <h3>Option B: Compile to a Native Executable</h3>
        <pre><code>{`gpx hello.gpx -o hello.exe
./hello.exe`}</code></pre>
        <h3>Option C: Launch the Interactive REPL</h3>
        <pre><code>{`gpx`}</code></pre>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4"><code className="text-[var(--text-muted)]">{`gpx> print("Welcome to GPX!")
Welcome to GPX!
gpx> 21 * 2;
=> 42 [int]`}</code></pre>
      </>
    ),
  },
  {
    id: 'variables',
    title: 'Variables and Basic Types',
    content: (
      <>
        <p>GPX features static type safety with automatic type inference:</p>
        <pre><code>{`fn main() -> int {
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
}`}</code></pre>
        <p>GPX primitive types: <code className="code-inline">bool</code>, <code className="code-inline">byte</code>, <code className="code-inline">short</code>, <code className="code-inline">int</code>, <code className="code-inline">long</code>, <code className="code-inline">char</code>, <code className="code-inline">float</code>, <code className="code-inline">double</code>, <code className="code-inline">string</code>, <code className="code-inline">void</code>.</p>
      </>
    ),
  },
  {
    id: 'control-flow',
    title: 'Control Flow',
    content: (
      <>
        <h3>Conditionals (if / else if / else)</h3>
        <pre><code>{`fn main() -> int {
    let score = 85;

    if score >= 90 {
        print("Grade: A");
    } else if score >= 80 {
        print("Grade: B");
    } else {
        print("Grade: C");
    }
    return 0;
}`}</code></pre>

        <h3>Loops</h3>
        <p>GPX supports <code className="code-inline">for .. in ..</code>, <code className="code-inline">while</code>, <code className="code-inline">repeat</code>, and C-style <code className="code-inline">for</code> loops:</p>
        <pre><code>{`fn main() -> int {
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
}`}</code></pre>
      </>
    ),
  },
  {
    id: 'functions',
    title: 'Functions',
    content: (
      <>
        <p>Functions are declared with <code className="code-inline">fn</code> and support parameters and explicit return types:</p>
        <pre><code>{`fn add(a: int, b: int) -> int {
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
}`}</code></pre>
      </>
    ),
  },
  {
    id: 'structs-oop',
    title: 'Structs & Object-Oriented Programming',
    content: (
      <>
        <p>GPX pairs lightweight C-style structs with modern OOP ergonomics: receiver methods, <code className="code-inline">pub</code>/<code className="code-inline">priv</code> visibility, interfaces (<code className="code-inline">implements</code>), and operator overloading (<code className="code-inline">+</code>, <code className="code-inline">==</code>, etc.).</p>
        <pre><code>{`struct Vector2D {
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
}`}</code></pre>
      </>
    ),
  },
  {
    id: 'stdlib',
    title: 'Standard Libraries',
    content: (
      <>
        <p>GPX ships with 23 built-in standard headers that require zero external dependencies:</p>
        <table>
          <thead>
            <tr><th>Header</th><th>Description</th><th>Key Functions / Types</th></tr>
          </thead>
          <tbody>
            <tr><td><code className="code-inline">io.gpx</code></td><td>File streams & quick I/O</td><td><code className="code-inline">fopen</code>, <code className="code-inline">read_file</code>, <code className="code-inline">write_file</code>, <code className="code-inline">file_exists</code></td></tr>
            <tr><td><code className="code-inline">math.gpx</code></td><td>Mathematical utilities</td><td><code className="code-inline">sqrt</code>, <code className="code-inline">pow</code>, <code className="code-inline">abs</code>, <code className="code-inline">sin</code>, <code className="code-inline">cos</code>, <code className="code-inline">min</code>, <code className="code-inline">max</code></td></tr>
            <tr><td><code className="code-inline">fs.gpx</code></td><td>High-level file system & File wrapper</td><td><code className="code-inline">fs_read_text</code>, <code className="code-inline">fs_write_text</code>, <code className="code-inline">fs_exists</code>, <code className="code-inline">fs_remove</code></td></tr>
            <tr><td><code className="code-inline">json.gpx</code></td><td>Lightweight JSON AST & serializer</td><td><code className="code-inline">JsonNode::new_object</code>, <code className="code-inline">add_property</code>, <code className="code-inline">to_string</code></td></tr>
            <tr><td><code className="code-inline">datetime.gpx</code></td><td>Date/time formatting & calendar helpers</td><td><code className="code-inline">DateTime::from_timestamp</code>, <code className="code-inline">format</code>, <code className="code-inline">is_leap_year</code></td></tr>
            <tr><td><code className="code-inline">list.gpx</code></td><td>Dynamic resizable array</td><td><code className="code-inline">list_create</code>, <code className="code-inline">list_push</code>, <code className="code-inline">list_pop</code>, <code className="code-inline">list_get</code></td></tr>
            <tr><td><code className="code-inline">hashmap.gpx</code></td><td>Associative hash table</td><td><code className="code-inline">map_create</code>, <code className="code-inline">map_put</code>, <code className="code-inline">map_get</code>, <code className="code-inline">map_has</code></td></tr>
          </tbody>
        </table>

        <h3>File System Example (<code className="code-inline">fs.gpx</code>)</h3>
        <pre><code>{`#include <fs.gpx>

fn main() -> int {
    fs_write_text("data.txt", "Hello from GPX File System!");

    if fs_exists("data.txt") == 1 {
        let content = fs_read_text("data.txt");
        print(content);
        fs_remove("data.txt");
    }
    return 0;
}`}</code></pre>
      </>
    ),
  },
  {
    id: 'tooling',
    title: 'Built-In Developer Tooling',
    content: (
      <>
        <h3>Project Scaffolding & Package Manager</h3>
        <pre><code>{`gpx new my_app
cd my_app
gpx pkg run
gpx pkg test`}</code></pre>

        <h3>Code Formatter & Static Linter</h3>
        <pre><code>{`gpx fmt src/main.gpx
gpx lint src/main.gpx`}</code></pre>

        <h3>Offline Documentation Engine</h3>
        <pre><code>{`# Terminal symbol search
gpx doc fs_read_text

# Launch local offline browser portal
gpx doc --serve`}</code></pre>

        <h3>Time-Travel Step Debugger</h3>
        <pre><code>{`gpx hello.gpx --debug`}</code></pre>

        <h3>RISC-V Register Map Simulation</h3>
        <pre><code>{`gpx hello.gpx --reg`}</code></pre>
      </>
    ),
  },
  {
    id: 'next-steps',
    title: 'Where to Go Next',
    content: (
      <div className="grid md:grid-cols-2 gap-4">
        <Link href="/docs/getting-started/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(245,197,66,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <Play className="h-5 w-5 text-[var(--accent)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Getting Started Guide</h3>
          <p className="text-[var(--text-muted)]">Installation, first program, and next steps</p>
        </Link>
        <Link href="/docs/language-spec/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(255,159,69,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent-purple)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <Code2 className="h-5 w-5 text-[var(--accent-purple)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Language Specification</h3>
          <p className="text-[var(--text-muted)]">Full EBNF grammar, type system, memory model</p>
        </Link>
        <Link href="/docs/cli-guide/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(52,211,153,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent-green)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <Terminal className="h-5 w-5 text-[var(--accent-green)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">CLI & Toolchain Guide</h3>
          <p className="text-[var(--text-muted)]">Commands, flags, debugging, backend emission</p>
        </Link>
        <Link href="/docs/repl-guide/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(245,197,66,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent-amber)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <Zap className="h-5 w-5 text-[var(--accent-amber)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">REPL & Debugger Guide</h3>
          <p className="text-[var(--text-muted)]">Interactive shell, step debugger, audio synth</p>
        </Link>
        <Link href="/docs/stdlib/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(248,113,113,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent-rose)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <BookOpen className="h-5 w-5 text-[var(--accent-rose)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Standard Library</h3>
          <p className="text-[var(--text-muted)]">All 23 built-in headers reference</p>
        </Link>
        <Link href="/docs/contributing/" className="card card-hover p-6 group">
          <div className="w-10 h-10 rounded-lg bg-[rgba(245,197,66,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent)] group-hover:text-[var(--bg-main)] transition-all duration-300">
            <Download className="h-5 w-5 text-[var(--accent)] group-hover:text-[var(--bg-main)] transition-colors" />
          </div>
          <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Contributing</h3>
          <p className="text-[var(--text-muted)]">Development setup, workflow, code style</p>
        </Link>
      </div>
    ),
  },
]

export default function TutorialPage() {
  return (
    <article className="prose-custom">
      <header className="mb-8 pb-6 border-b border-[var(--border)]">
        <span className="badge badge-green mb-4 inline-block">10 Minutes</span>
        <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-main)] mb-4">
          10-Minute Beginner Tutorial
        </h1>
        <p className="text-lg text-[var(--text-muted)] max-w-2xl">
          Welcome to <strong>GPX (Guided Programming eXperience)</strong>! GPX is a modern, statically-typed systems programming language engineered for high performance, embedded microcontrollers (like RISC-V), WebAssembly, and systems software â€” while keeping syntax intuitive and approachable.
        </p>
      </header>

      <nav className="hidden lg:sticky lg:top-24 lg:self-start mb-8 p-4 bg-[var(--bg-surface)] border border-[var(--border)] rounded-xl">
        <h3 className="font-semibold text-[var(--text-main)] mb-3">Table of Contents</h3>
        <ul className="space-y-1">
          {sections.map((section) => (
            <li key={section.id}>
              <a href={`#${section.id}`} className="text-sm text-[var(--text-muted)] hover:text-[var(--accent)] transition-colors block py-1">
                {section.title}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      {sections.map((section) => (
        <section key={section.id} id={section.id} className="mb-12 pb-8 border-b border-[var(--border)] last:border-0 last:pb-0">
          <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
            {section.title}
          </h2>
          <div>{section.content}</div>
        </section>
      ))}

      <footer className="bg-[var(--bg-sidebar)] border border-[var(--border)] rounded-xl p-8 text-center">
        <h2 className="text-xl font-bold text-[var(--text-main)] mb-4">Ready to Build?</h2>
        <p className="text-[var(--text-muted)] mb-6 max-w-xl mx-auto">
          You've learned the basics of GPX. Now explore the standard library, build a project,
          or dive into the language specification.
        </p>
        <Link href="/docs/getting-started/" className="btn-primary inline-flex items-center gap-2">
          <Play className="h-5 w-5" aria-hidden="true" />
          Start Building
        </Link>
      </footer>
    </article>
  )
}