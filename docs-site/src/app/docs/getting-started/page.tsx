import React from 'react'
import { Metadata } from 'next'
import Link from 'next/link'
import { ArrowRight, Terminal, Download, Github, Zap, BookOpen } from 'lucide-react'

export const metadata: Metadata = {
  title: 'Getting Started',
  description: 'Install GPX and run your first program in 60 seconds. Quickstart guide for the Guided Programming eXperience.',
}

const installMethods = [
  {
    title: 'From Source (Recommended)',
    description: 'Full open-source compiler with all features',
    commands: [
      'git clone https://github.com/nishit0072e/gpx-lang.git',
      'cd gpx-lang',
      'pip install -e .',
      'gpx --version',
    ],
    badge: 'Full Featured',
  },
  {
    title: 'Direct pip Install',
    description: 'Quick install from GitHub',
    commands: [
      'pip install git+https://github.com/nishit0072e/gpx-lang.git',
    ],
    badge: 'Fastest',
  },
  {
    title: 'Pre-built Binaries',
    description: 'Standalone executables for Windows/Linux',
    commands: [
      '# Download from GitHub Releases',
      'gpx --version',
    ],
    badge: 'No Python Required',
  },
]

const quickstartSteps = [
  {
    number: '01',
    title: 'Create hello.gpx',
    code: `fn main() -> int {
    print("Hello, GPX!");
    return 0;
}`,
    description: 'Save this as your first GPX program',
  },
  {
    number: '02',
    title: 'Run Instantly (VM)',
    command: 'gpx hello.gpx --run',
    output: 'Hello, GPX!\n[Program returned: 0]',
    description: 'Execute directly in the IR Virtual Machine',
  },
  {
    number: '03',
    title: 'Compile to Native Binary',
    command: 'gpx hello.gpx -o hello.exe',
    output: '[OK] Native binary compiled successfully -> hello.exe\nHello, GPX!',
    description: 'Generate standalone executable via GCC',
  },
  {
    number: '04',
    title: 'Try the REPL',
    command: 'gpx',
    output: 'gpx> print("Interactive!")\nInteractive!\ngpx> 21 * 2\n=> 42 [int]',
    description: 'Interactive shell with time-travel debugger',
  },
]

const nextSteps = [
  { href: '/docs/tutorial/', title: '10-Minute Tutorial', description: 'Hands-on guide covering variables, control flow, functions, structs, and standard libraries', icon: BookOpen },
  { href: '/docs/language-spec/', title: 'Language Specification', description: 'Complete EBNF grammar, type system, memory model, and architecture overview', icon: Zap },
  { href: '/docs/cli-guide/', title: 'CLI & Toolchain Guide', description: 'All commands, flags, debugging, inspection, and code generation options', icon: Terminal },
  { href: '/docs/repl-guide/', title: 'REPL & Debugger', description: 'Interactive shell, step debugger, memory inspector, and audio synthesis', icon: Github },
  { href: '/docs/stdlib/', title: 'Standard Library Reference', description: 'All 23 built-in headers: I/O, JSON, DSA, graphics, audio, embedded', icon: Download },
]

export default function GettingStartedPage() {
  return (
    <article className="prose-custom">
      <header className="mb-8 pb-6 border-b border-[var(--border)]">
        <span className="badge badge-blue mb-4 inline-block">Start Here</span>
        <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-main)] mb-4">
          Getting Started with GPX
        </h1>
        <p className="text-lg text-[var(--text-muted)] max-w-2xl">
          Install GPX in seconds and run your first program. Choose from source installation,
          pip, or pre-built binaries â€” all with zero external dependencies.
        </p>
      </header>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Zap className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Installation Methods
        </h2>
        <div className="grid md:grid-cols-3 gap-6">
          {installMethods.map((method, index) => (
            <article key={method.title} className="card card-hover p-6 relative">
              <span className="badge badge-purple mb-3 inline-block">{method.badge}</span>
              <h3 className="text-xl font-bold text-[var(--text-main)] mb-2">{method.title}</h3>
              <p className="text-[var(--text-muted)] mb-4">{method.description}</p>
              <div className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 font-mono text-sm overflow-x-auto">
                {method.commands.map((cmd, i) => (
                  <div key={i} className="text-[var(--text-main)]">
                    <span className="text-[var(--text-subtle)]">$ </span>{cmd}
                  </div>
                ))}
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          60-Second Quickstart
        </h2>
        <div className="space-y-8">
          {quickstartSteps.map((step) => (
            <article key={step.number} className="card card-hover p-6">
              <div className="flex items-start gap-4">
                <span className="flex-shrink-0 w-10 h-10 rounded-xl bg-[rgba(245,197,66,0.1)] flex items-center justify-center font-bold text-[var(--accent)] text-lg">
                  {step.number}
                </span>
                <div className="flex-1 min-w-0">
                  <h3 className="text-xl font-bold text-[var(--text-main)] mb-2">{step.title}</h3>
                  {step.code && (
                    <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 mb-3 overflow-x-auto"><code className="font-mono text-sm text-[var(--text-main)]">{step.code}</code></pre>
                  )}
                  {step.command && (
                    <>
                      <div className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 mb-2 font-mono text-sm">
                        <span className="text-[var(--accent-green)]">$ </span>
                        <span className="text-[var(--text-main)]">{step.command}</span>
                      </div>
                      {step.output && (
                        <pre className="bg-[var(--bg-code)] border border-[var(--border)] rounded-lg p-4 mb-2 overflow-x-auto"><code className="font-mono text-sm text-[var(--text-muted)]">{step.output}</code></pre>
                      )}
                    </>
                  )}
                  <p className="text-[var(--text-muted)] text-sm">{step.description}</p>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          What's Next?
        </h2>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {nextSteps.map((step) => (
            <Link
              key={step.title}
              href={step.href}
              className="card card-hover p-6 group"
            >
              <div className="w-10 h-10 rounded-lg bg-[rgba(245,197,66,0.1)] flex items-center justify-center mb-4 group-hover:bg-[var(--accent)] group-hover:text-[var(--bg-main)] transition-all duration-300">
                <step.icon className="h-5 w-5 text-[var(--accent)] group-hover:text-[var(--bg-main)] transition-colors" aria-hidden="true" />
              </div>
              <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">{step.title}</h3>
              <p className="text-[var(--text-muted)] text-sm mb-4">{step.description}</p>
              <span className="inline-flex items-center gap-1 text-sm font-semibold text-[var(--accent)] hover:text-[var(--accent-hover)] transition-colors">
                Read more
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden="true" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="bg-[var(--bg-sidebar)] border border-[var(--border)] rounded-xl p-8">
        <h2 className="text-xl font-bold text-[var(--text-main)] mb-4">Need Help?</h2>
        <div className="grid sm:grid-cols-3 gap-4">
          <Link href="https://github.com/nishit0072e/gpx-lang/issues" target="_blank" rel="noopener noreferrer" className="btn-secondary w-full sm:w-auto justify-center">
            <Github className="h-5 w-5 mr-2" aria-hidden="true" />
            Report an Issue
          </Link>
          <Link href="https://github.com/nishit0072e/gpx-lang/discussions" target="_blank" rel="noopener noreferrer" className="btn-secondary w-full sm:w-auto justify-center">
            <BookOpen className="h-5 w-5 mr-2" aria-hidden="true" />
            Start a Discussion
          </Link>
          <Link href="/docs/contributing/" className="btn-secondary w-full sm:w-auto justify-center">
            <Zap className="h-5 w-5 mr-2" aria-hidden="true" />
            Contribute to GPX
          </Link>
        </div>
      </section>
    </article>
  )
}