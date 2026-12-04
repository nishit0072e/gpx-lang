import React from 'react'
import { Metadata } from 'next'
import { Terminal, Zap, Play, Pause, RotateCcw, Database, Music, Code2, Search, Download } from 'lucide-react'

export const metadata: Metadata = {
  title: 'REPL & Debugger',
  description: 'Complete guide to GPX Interactive REPL: persistent session state, live evaluation, audio synthesis, time-travel debugger, and memory inspection.',
}

const metaCommands = [
  { command: '.help', shorthand: '.h', description: 'Displays the help menu and quick examples' },
  { command: '.vars', shorthand: '.v', description: 'Lists all active variables, values, and runtime types' },
  { command: '.funcs', shorthand: '.f', description: 'Lists all user-defined functions registered in the session' },
  { command: '.mem, .heap', shorthand: '', description: 'Inspects active heap blocks, byte allocations, and freed status' },
  { command: '.step <expr>', shorthand: '', description: 'Launches the Real-Time Memory & Instruction Debugger on an expression' },
  { command: '.ir', shorthand: '', description: 'Displays Three-Address Code (TAC) IR generated for the last command' },
  { command: '.ast', shorthand: '', description: 'Displays the parsed Abstract Syntax Tree for the last command' },
  { command: '.load <file.gpx>', shorthand: '', description: 'Loads, compiles, and registers a .gpx source file into the session' },
  { command: '.clear', shorthand: '', description: 'Clears the terminal screen' },
  { command: '.reset', shorthand: '', description: 'Resets session variables, functions, and heap to a clean state' },
  { command: '.exit, .quit', shorthand: '.q', description: 'Exits the interactive shell' },
]

const debuggerCommands = [
  { key: 'n', command: 'Next Step', description: 'Executes the current TAC instruction and advances' },
  { key: 's', command: 'Step In', description: 'Steps into the function call' },
  { key: 'b', command: 'Step Backward', description: 'Time-travel rewinds to the preceding execution snapshot' },
  { key: 'c', command: 'Continue', description: 'Runs all remaining instructions to completion' },
  { key: 'r', command: 'Registers', description: 'Displays active local variables and TAC temporaries' },
  { key: 'm', command: 'Memory / Heap', description: 'Dumps full heap block states, offsets, and data buffers' },
  { key: 'k', command: 'Call Stack', description: 'Displays the active call stack frames' },
  { key: 'q', command: 'Quit', description: 'Exits the debugger and returns to the gpx> prompt' },
]

const soundEffects = [
  { name: 'sound_sfx_coin()', description: 'Classic 8-bit coin pickup chime (987 Hz â†’ 1318 Hz)' },
  { name: 'sound_sfx_laser()', description: 'Downward frequency-sweep laser SFX' },
  { name: 'sound_sfx_jump()', description: 'Upward pitch sweep jump sound' },
  { name: 'sound_sfx_powerup()', description: 'Multi-frequency arpeggio power-up' },
  { name: 'sound_sfx_gameover()', description: 'Descending minor chromatic sequence' },
]

export default function ReplGuidePage() {
  return (
    <main className="prose-custom">
      <header className="mb-8 pb-6 border-b border-[var(--border)]">
        <span className="badge badge-amber mb-4 inline-block">Interactive Shell</span>
        <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-main)] mb-4">
          REPL & Debugger Guide
        </h1>
        <p className="text-lg text-[var(--text-muted)] max-w-2xl">
          The GPX Interactive Shell provides an immediate, stateful Read-Eval-Print Loop for rapid prototyping, interactive learning, audio playback, 2D turtle graphics, and real-time step-through memory inspection with time-travel rewinding.
        </p>
      </header>

      <section className="mb-12" id="quick-start">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Play className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Quick Start
        </h2>
        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Launching the REPL</h3>
        <pre><code>{`gpx --repl`}</code></pre>
        <p className="text-[var(--text-muted)] mb-4">Or via the Python module:</p>
        <pre><code>{`python -m compiler.main --repl`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Welcome Banner</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`================================================================================
          GPX Interactive Shell v0.9.1 (Guided Programming eXperience)
================================================================================
Welcome! Type GPX expressions, declarations, or DSA & sound statements.
Type .help for commands, .vars to view variables, .step <expr> to debug, .exit to quit.

gpx> `}</code></pre>
      </section>

      <section className="mb-12" id="meta-commands">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Terminal className="h-6 w-6 text-[var(--accent-purple)]" aria-hidden="true" />
          REPL Meta Commands
        </h2>
        <p className="text-[var(--text-muted)] mb-4">
          Commands begin with a period (<code className="code-inline">.</code>) and execute shell management operations rather than GPX code.
        </p>
        <div className="overflow-x-auto">
          <table>
            <thead>
              <tr>
                <th>Command</th>
                <th>Shorthand</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              {metaCommands.map((cmd) => (
                <tr key={cmd.command}>
                  <td><code className="code-inline">{cmd.command}</code></td>
                  <td><code className="code-inline">{cmd.shorthand || 'â€”'}</code></td>
                  <td className="text-[var(--text-muted)]">{cmd.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mb-12" id="core-features">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Code2 className="h-6 w-6 text-[var(--accent-green)]" aria-hidden="true" />
          Core Features & Syntax
        </h2>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Direct Expression Evaluation</h3>
        <p className="text-[var(--text-muted)] mb-4">
          Expressions entered into the prompt are evaluated immediately and printed with their evaluated value and type tag:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> 40 + 2
=> 42 [int]

gpx> 12.5 * 2.0
=> 25.0 [double]

gpx> "Hello, " + "GPX!"
=> "Hello, GPX!" [string]

gpx> 10 > 5 && 3 <= 8
=> true [bool]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Variable Declarations & State Persistence</h3>
        <p className="text-[var(--text-muted)] mb-4">
          Variables declared with <code className="code-inline">let</code> or <code className="code-inline">const</code> persist across REPL inputs:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> let a = 12.5
a declared.

gpx> a
=> 12.5 [double]

gpx> let b = a * 2.0
b declared.

gpx> print(b)
25.0

gpx> .vars

=== SESSION VARIABLES ===
  a = 12.5  [float]
  b = 25.0  [float]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Built-in Runtime Type Reflection</h3>
        <p className="text-[var(--text-muted)] mb-4">
          Inspect the runtime type of any variable or expression using <code className="code-inline">type()</code> or <code className="code-inline">typeof()</code>:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> let x = 42
x declared.

gpx> type(x)
=> "int" [string]

gpx> let msg = "GPX Systems Language"
msg declared.

gpx> type(msg)
=> "string" [string]

gpx> type(12.5)
=> "float" [string]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Semicolon Flexibility</h3>
        <p className="text-[var(--text-muted)] mb-4">
          Semicolons are optional for expressions. Semicolons immediately preceding a closing brace <code className="code-inline">{'}'}</code> are optional:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> fn square(x: int) -> int { return x * x }
[Registered: square]

gpx> square(9)
=> 81 [int]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Multiline Function & Block Input</h3>
        <p className="text-[var(--text-muted)] mb-4">
          When an opening brace <code className="code-inline">{'{'}</code> is left unclosed, the REPL automatically enters multiline mode:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> fn fib(n: int) -> int {
...      if (n <= 1) {
...          return n;
...      }
...      return fib(n - 1) + fib(n - 2);
...   }
[Registered: fib]

gpx> fib(10)
=> 55 [int]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Standard Library Headers</h3>
        <p className="text-[var(--text-muted)] mb-4">
          Include any GPX standard library header at any point in your session:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> #include <io.gpx>
[Included library]

gpx> #include <sound.gpx>
[Included library]

gpx> #include <list.gpx>
[Included library]`}</code></pre>
      </section>

      <section className="mb-12" id="sound-synthesis">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Music className="h-6 w-6 text-[var(--accent-rose)]" aria-hidden="true" />
          Interactive Sound & Audio Synthesizer
        </h2>
        <p className="text-[var(--text-muted)] mb-4">
          Because the GPX REPL runs inside the Three-Address Code Virtual Machine with direct hardware bindings, audio commands play instantly through your speakers.
        </p>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Preset Sound Effects (SFX)</h3>
        <div className="grid md:grid-cols-2 gap-4 mb-6">
          {soundEffects.map((sfx) => (
            <div key={sfx.name} className="card p-4">
              <code className="code-inline text-sm mb-2 block">{sfx.name}</code>
              <p className="text-[var(--text-muted)] text-sm">{sfx.description}</p>
            </div>
          ))}
        </div>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Musical Melodies & Note Synthesizer</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> sound_play_note("C4", 250);
gpx> sound_play_note("E4", 250);
gpx> sound_play_note("G4", 250);
gpx> sound_play_note("C5", 500);`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Raw Waveform Synthesis & WAV Export</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> sound_export_sfx("my_coin.wav", SOUND_SFX_COIN);
=> 1 [int]`}</code></pre>
      </section>

      <section className="mb-12" id="dsa-oop">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Database className="h-6 w-6 text-[var(--accent-blue)]" aria-hidden="true" />
          DSA & OOP in the REPL
        </h2>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Dynamic Data Structures (<code className="code-inline">list.gpx</code>)</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> #include <list.gpx>
[Included library]

gpx> let list = list_create();
list declared.

gpx> list.push(10);
gpx> list.push(20);
gpx> list.push(30);

gpx> list.len
=> 3 [int]

gpx> list.get(1)
=> 20 [int]

gpx> list.pop()
=> 30 [int]`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Structs and Object-Oriented Methods</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> struct Counter { val: int }
[Registered: Counter]

gpx> fn (c: *Counter) increment(delta: int) { c->val = c->val + delta; }
[Registered: increment]

gpx> let my_c = Counter { val: 100 };
my_c declared.

gpx> my_c.increment(50);
gpx> my_c.val
=> 150 [int]`}</code></pre>
      </section>

      <section className="mb-12" id="debugger">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Zap className="h-6 w-6 text-[var(--accent-amber)]" aria-hidden="true" />
          Real-Time Memory & Instruction Debugger (<code className="code-inline">.step</code>)
        </h2>
        <p className="text-[var(--text-muted)] mb-4">
          The GPX REPL includes a step-through debugger with <strong>time-travel rewinding</strong> and <strong>heap allocation inspection</strong>.
        </p>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Stepping into an Expression</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> #include <memory.gpx>
[Included library]

gpx> .step let p = malloc(32);`}</code></pre>

        <p className="text-[var(--text-muted)] mb-4">
          The terminal opens the interactive inspector with registers, heap blocks, and upcoming TAC instructions:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`================================================================================
          GPX REAL-TIME MEMORY & INSTRUCTION INSPECTOR
================================================================================
Function: main | IP: 1 / 4 | Cycles: 1
Instruction: [AllocIR] t0 = malloc 32

--- REGISTERS / ENVIRONMENT ---
  t0: <HeapPointer #1+0>

--- ACTIVE HEAP BLOCKS (1 total, 32 bytes) ---
  Block #01: 32B | Status: ACTIVE | Data: [0, 0, 0, 0, 0, 0, 0, 0]

--- UPCOMING TAC INSTRUCTIONS ---
  -> 0001: t0 = malloc 32
     0002: p = t0
     0003: return 0

Debugger: [n]ext, [s]tep, [b]ack, [c]ont, [r]egs, [m]em, [k]stack, [q]uit
dbg> `}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">Debugger Commands</h3>
        <div className="overflow-x-auto">
          <table>
            <thead>
              <tr>
                <th>Key</th>
                <th>Command</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              {debuggerCommands.map((cmd) => (
                <tr key={cmd.key}>
                  <td><kbd className="px-2 py-1 bg-[var(--bg-code)] rounded text-[var(--accent)] font-mono">{cmd.key}</kbd></td>
                  <td><code className="code-inline">{cmd.command}</code></td>
                  <td className="text-[var(--text-muted)]">{cmd.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-6 p-4 bg-[rgba(245,197,66,0.1)] border border-[var(--accent-amber)] rounded-lg">
          <p className="text-[var(--accent-amber)] font-medium">
            <strong>Key Feature:</strong> Press <kbd className="px-2 py-1 bg-[var(--bg-code)] rounded text-[var(--accent)] font-mono">b</kbd> for <strong>time-travel backward</strong> â€” rewind execution to previous snapshots!
          </p>
        </div>
      </section>

      <section className="mb-12" id="ir-ast">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Search className="h-6 w-6 text-[var(--accent-purple)]" aria-hidden="true" />
          Inspecting TAC IR and AST
        </h2>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">View TAC Intermediate Representation (<code className="code-inline">.ir</code>)</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> let total = (10 + 20) * 3
total declared.

gpx> .ir

=== TAC IR OF LAST EVALUATION ===
function gpx_anon_run():
    t0 = 10 + 20
    t1 = t0 * 3
    total = t1
    return 0`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-8">View Abstract Syntax Tree (<code className="code-inline">.ast</code>)</h3>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> .ast

=== AST OF LAST EVALUATION ===
Program(
  FnDecl(gpx_anon_run() -> int Block([
    VarDecl(total: None = BinaryOp(*
      BinaryOp(+
        Integer(10),
        Integer(20)
      ),
      Integer(3)
    )),
    Return(Integer(0))
  ]))
)`}</code></pre>
      </section>

      <section className="mb-12" id="loading-files">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Download className="h-6 w-6 text-[var(--accent-blue)]" aria-hidden="true" />
          Loading External Files (<code className="code-inline">.load</code>)
        </h2>
        <p className="text-[var(--text-muted)] mb-4">
          Load complete <code className="code-inline">.gpx</code> source programs directly into your interactive session:
        </p>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto"><code className="text-[var(--text-main)]">{`gpx> .load examples/24_oop_bank_account.gpx
[OK] Loaded and evaluated 24_oop_bank_account.gpx

gpx> .funcs

=== REGISTERED FUNCTIONS ===
  fn account_create(id, initial_balance)
  fn deposit(acc, amount)
  fn print_summary(acc)
  fn withdraw(acc, amount)`}</code></pre>
        <p className="text-[var(--text-muted)] mt-4">
          Now all functions and structs defined in the file can be called and inspected interactively!
        </p>
      </section>

      <section className="bg-[var(--bg-sidebar)] border border-[var(--border)] rounded-xl p-8">
        <h2 className="text-xl font-bold text-[var(--text-main)] mb-4">Summary & Cheat Sheet</h2>
        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 overflow-x-auto text-left"><code className="text-[var(--text-main)]">{`Launch:
  gpx --repl

Key Commands:
  .vars               List session variables and types
  .funcs              List registered functions
  .mem                Inspect heap memory blocks
  .step <expr>        Step into memory debugger
  .ir                 Show generated TAC IR
  .ast                Show syntax tree
  .load <file.gpx>    Load file into session
  .reset              Clear all state
  .exit               Quit shell

Special Features:
  type(x)             Inspect runtime type ("int", "float", "string", etc.)
  sound_sfx_*()       Play immediate sound effects
  { ... }             Multi-line automatic indentation`}</code></pre>
      </section>
    </main>
  )
}