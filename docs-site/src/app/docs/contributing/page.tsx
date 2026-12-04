import React from 'react'
import { Metadata } from 'next'
import { Terminal, Github, Code2, Zap, BookOpen, Shield, Download, ArrowRight } from 'lucide-react'

export const metadata: Metadata = {
  title: 'Contributing',
  description: 'Development setup, workflow, code style, and contribution guidelines for the GPX programming language.',
}

export default function ContributingPage() {
  return (
    <article className="prose-custom">
      <header className="mb-8 pb-6 border-b border-[var(--border)]">
        <span className="badge badge-purple mb-4 inline-block">Community</span>
        <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-main)] mb-4">
          Contributing to GPX
        </h1>
        <p className="text-lg text-[var(--text-muted)] max-w-2xl">
          Thank you for your interest in contributing to <strong>GPX (Guided Programming eXperience)</strong>!
          We welcome contributions from developers, hobbyists, students, and educators.
        </p>
      </header>

      <section className="mb-12" id="development-setup">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Terminal className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Development Setup
        </h2>
        <p className="text-[var(--text-muted)] mb-4">
          GPX is built with a pure Python self-contained compiler pipeline and native code generation backends.
        </p>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">1. Clone the Repository</h3>
        <pre><code>{`git clone https://github.com/nishit0072e/gpx-lang.git
cd gpx-lang`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-6">2. Verify Environment</h3>
        <p className="text-[var(--text-muted)] mb-3">
          Python 3.10 or newer is required:
        </p>
        <pre><code>{`python --version`}</code></pre>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3 mt-6">3. Run the Test Suite</h3>
        <pre><code>{`python -m unittest discover tests`}</code></pre>
        <p className="text-[var(--text-muted)] mt-3">
          All 239 unit and integration tests should pass with zero failures.
        </p>
      </section>

      <section className="mb-12" id="project-organization">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Code2 className="h-6 w-6 text-[var(--accent-purple)]" aria-hidden="true" />
          Project Organization
        </h2>
        <div className="grid md:grid-cols-2 gap-4">
          {[
            { path: 'compiler/', title: 'Compiler Pipeline', description: 'Lexer, Parser, AST, Semantic Analyzer, TAC IR, IR VM, Optimizers, Backends (C, RISC-V, WASM)' },
            { path: 'include/ & lib/', title: 'Standard Libraries', description: 'Built-in headers: io.gpx, fs.gpx, datetime.gpx, json.gpx, math.gpx, list.gpx, hashmap.gpx, draw.gpx, sound.gpx, vega/bsp.gpx, etc.' },
            { path: 'examples/', title: 'Demonstration Programs', description: '48+ curated programs covering syntax, DSA, OOP, WebAssembly, 8-bit audio, turtle graphics, and RISC-V' },
            { path: 'docs/', title: 'Documentation', description: 'Architecture guides, offline portal, LaTeX specification, CLI reference, REPL guide, language comparison' },
            { path: 'tests/', title: 'Test Suites', description: 'Comprehensive unit and integration regression suites across all compiler subsystems' },
            { path: 'editors/vscode/', title: 'VS Code Extension', description: 'Official Antigravity extension with syntax highlighting, LSP diagnostics, DAP debugging' },
          ].map((item) => (
            <div key={item.path} className="card p-6">
              <code className="code-inline text-base mb-2 block">{item.path}</code>
              <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">{item.title}</h3>
              <p className="text-[var(--text-muted)] text-sm">{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-12" id="development-workflow">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Zap className="h-6 w-6 text-[var(--accent-amber)]" aria-hidden="true" />
          Development Workflow
        </h2>

        <h3 className="text-xl font-semibold text-[var(--text-main)] mb-3">Creating a New Feature</h3>
        <ol className="space-y-4 text-[var(--text-muted)]">
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-8 h-8 rounded-full bg-[var(--accent)] text-[var(--bg-main)] font-bold flex items-center justify-center">1</span>
            <div>
              <p className="font-medium text-[var(--text-main)]">Create a descriptive branch:</p>
              <pre><code>{`git checkout -b feature/my-new-feature`}</code></pre>
            </div>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-8 h-8 rounded-full bg-[var(--accent)] text-[var(--bg-main)] font-bold flex items-center justify-center">2</span>
            <div>
              <p className="font-medium text-[var(--text-main)]">Format source files before submitting:</p>
              <pre><code>{`python -m compiler.main fmt examples/`}</code></pre>
            </div>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-8 h-8 rounded-full bg-[var(--accent)] text-[var(--bg-main)] font-bold flex items-center justify-center">3</span>
            <div>
              <p className="font-medium text-[var(--text-main)]">Run static diagnostics:</p>
              <pre><code>{`python -m compiler.main lint examples/`}</code></pre>
            </div>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-8 h-8 rounded-full bg-[var(--accent)] text-[var(--bg-main)] font-bold flex items-center justify-center">4</span>
            <div>
              <p className="font-medium text-[var(--text-main)]">Ensure all unit tests pass with zero regressions:</p>
              <pre><code>{`python -m unittest discover tests`}</code></pre>
            </div>
          </li>
        </ol>
      </section>

      <section className="mb-12" id="code-style">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Shield className="h-6 w-6 text-[var(--accent-green)]" aria-hidden="true" />
          Code Style & Conventions
        </h2>
        <div className="space-y-4">
          {[
            'Language Features: Any new syntax or standard library additions must include corresponding test cases in <code className="code-inline">tests/</code>',
            'Error Messages: Always provide helpful, beginner-friendly compiler diagnostics with actionable suggestions',
            'Backends: New intermediate representation (TAC) instructions should be handled consistently across the IR Virtual Machine and native code generator',
            'Documentation: Update relevant documentation files when adding new features or changing behavior',
            'Commits: Write clear, descriptive commit messages following conventional commit format',
            'Code Review: All changes require review before merging; address all review comments',
          ].map((item, index) => (
            <div key={index} className="card p-4 flex items-start gap-3">
              <span className="flex-shrink-0 w-6 h-6 rounded-full bg-[rgba(245,197,66,0.1)] flex items-center justify-center text-[var(--accent)] font-bold text-sm">
                {index + 1}
              </span>
              <p className="text-[var(--text-muted)]">{item}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-12" id="areas-to-contribute">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <BookOpen className="h-6 w-6 text-[var(--accent-blue)]" aria-hidden="true" />
          Areas to Contribute
        </h2>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            { title: 'Compiler Frontend', icon: Code2, color: 'blue', items: ['Lexer/parser improvements', 'Better error messages', 'Type inference enhancements', 'New syntax features'] },
            { title: 'IR & Optimizations', icon: Zap, color: 'amber', items: ['Constant folding', 'Dead code elimination', 'Algebraic simplifications', 'Loop optimizations'] },
            { title: 'Code Generation', icon: Terminal, color: 'green', items: ['RISC-V register allocation', 'ARM64 backend', 'WebAssembly improvements', 'C99 emission quality'] },
            { title: 'Standard Library', icon: BookOpen, color: 'purple', items: ['New headers (HTTP, crypto)', 'Data structure enhancements', 'Graphics/audio features', 'Embedded HAL expansions'] },
            { title: 'Developer Tools', icon: Shield, color: 'rose', items: ['LSP/DAP improvements', 'Formatter enhancements', 'Linter rules', 'REPL features'] },
            { title: 'Documentation', icon: Download, color: 'purple', items: ['Tutorial expansions', 'API reference', 'Architecture guides', 'Translation efforts'] },
          ].map((area) => (
            <div key={area.title} className="card card-hover p-6">
              <div className={`w-10 h-10 rounded-lg flex items-center justify-center mb-4 bg-[rgba(245,197,66,0.1)]`}>
                <area.icon className={`h-5 w-5 text-[var(--accent-${area.color})]`} aria-hidden="true" />
              </div>
              <h3 className="text-lg font-bold text-[var(--text-main)] mb-3">{area.title}</h3>
              <ul className="space-y-1 text-[var(--text-muted)] text-sm">
                {area.items.map((item) => (
                  <li key={item} className="flex items-start gap-1">
                    <span className="text-[var(--accent)]">â–¸</span> {item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-12" id="community">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Github className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Community & Questions
        </h2>
        <div className="grid md:grid-cols-3 gap-6">
          <a href="https://github.com/nishit0072e/gpx-lang/issues" target="_blank" rel="noopener noreferrer" className="card card-hover p-6 text-center">
            <Github className="h-10 w-10 mx-auto mb-4 text-[var(--accent)]" aria-hidden="true" />
            <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Report Issues</h3>
            <p className="text-[var(--text-muted)]">Found a bug? Have a feature request? Open an issue on GitHub.</p>
          </a>
          <a href="https://github.com/nishit0072e/gpx-lang/discussions" target="_blank" rel="noopener noreferrer" className="card card-hover p-6 text-center">
            <BookOpen className="h-10 w-10 mx-auto mb-4 text-[var(--accent-purple)]" aria-hidden="true" />
            <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Discussions</h3>
            <p className="text-[var(--text-muted)]">Ask questions, share ideas, and connect with other GPX developers.</p>
          </a>
          <a href="https://github.com/nishit0072e/gpx-lang/pulls" target="_blank" rel="noopener noreferrer" className="card card-hover p-6 text-center">
            <Zap className="h-10 w-10 mx-auto mb-4 text-[var(--accent-green)]" aria-hidden="true" />
            <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">Pull Requests</h3>
            <p className="text-[var(--text-muted)]">Submit your contributions via pull requests. We review all PRs!</p>
          </a>
        </div>
      </section>

      <section className="bg-[var(--bg-sidebar)] border border-[var(--border)] rounded-xl p-8 text-center">
        <h2 className="text-xl font-bold text-[var(--text-main)] mb-4">Ready to Contribute?</h2>
        <p className="text-[var(--text-muted)] mb-6 max-w-xl mx-auto">
          Every contribution matters â€” whether it's fixing a typo, adding a test case, or implementing a new backend.
          Join us in building the Guided Programming eXperience!
        </p>
        <a href="https://github.com/nishit0072e/gpx-lang" target="_blank" rel="noopener noreferrer" className="btn-primary inline-flex items-center gap-2">
          <Github className="h-5 w-5" aria-hidden="true" />
          View on GitHub
          <ArrowRight className="h-5 w-5" aria-hidden="true" />
        </a>
      </section>
    </article>
  )
}