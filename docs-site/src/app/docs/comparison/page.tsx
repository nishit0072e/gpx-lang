import React from 'react'
import { Metadata } from 'next'
import { Zap, Shield, Cpu, Database, Globe, Code2, TrendingUp, Award } from 'lucide-react'

export const metadata: Metadata = {
  title: 'Language Comparison',
  description: 'How GPX compares to C, Rust, Go, Zig, and C++ — syntactic lineage, architectural pros & cons, scalability, speed, and memory management.',
}

const badgeByColor: Record<string, string> = {
  rose: 'badge badge-rose',
  amber: 'badge badge-amber',
  blue: 'badge badge-blue',
  purple: 'badge badge-purple',
  green: 'badge badge-green',
}

const comparisonData = [
  {
    feature: 'Paradigm',
    gpx: 'Imperative, Static Systems',
    c: 'Imperative, Procedural',
    rust: 'Multi-paradigm, Systems',
    go: 'Concurrent, Procedural',
    zig: 'Imperative, Systems',
  },
  {
    feature: 'Typing Discipline',
    gpx: 'Static, Strong, Inferred',
    c: 'Static, Weak (Permissive casts)',
    rust: 'Static, Very Strong, Inferred',
    go: 'Static, Strong, Inferred',
    zig: 'Static, Strong, Inferred',
  },
  {
    feature: 'Syntax Style',
    gpx: 'Modern (let, fn -> T)',
    c: 'Legacy (int x; int f())',
    rust: 'Modern (let, fn -> T)',
    go: 'Modern (var, func)',
    zig: 'Modern (const/var, fn)',
  },
  {
    feature: 'Memory Model',
    gpx: 'Stack / Planned Arena',
    c: 'Manual (malloc/free)',
    rust: 'Affine types / Borrow Checker',
    go: 'Garbage Collected',
    zig: 'Explicit Allocators',
  },
  {
    feature: 'Runtime Overhead',
    gpx: 'Zero',
    c: 'Zero',
    rust: 'Zero (Minimal stdlib)',
    go: 'High (GC + Scheduler)',
    zig: 'Zero',
  },
  {
    feature: 'Compilation Model',
    gpx: 'Multi-tier TAC IR -> C/ASM',
    c: 'Direct AST -> Machine',
    rust: 'HIR -> MIR -> LLVM',
    go: 'Direct SSA -> Machine',
    zig: 'Clang/LLVM / Self-hosted',
  },
  {
    feature: 'Binary Footprint',
    gpx: '~40 KB',
    c: '~20-50 KB',
    rust: '~300 KB - 1 MB',
    go: '~2-10 MB',
    zig: '~20-60 KB',
  },
  {
    feature: 'Target Portability',
    gpx: 'Universal (C99 + RISC-V)',
    c: 'Architecture-dependent',
    rust: 'Universal (LLVM)',
    go: 'Many (Go compiler)',
    zig: 'Universal (LLVM / C / Self)',
  },
  {
    feature: 'Startup Latency',
    gpx: 'Instant (~1ms)',
    c: 'Instant (~1ms)',
    rust: 'Instant (~1ms)',
    go: '~10-20ms',
    zig: 'Instant (~1ms)',
  },
]

const pros = [
  'Clean & modern language ergonomics with familiar syntax',
  'Zero-overhead runtime: no GC, no interpreter, minimal RAM',
  'Architectural decoupling: independent frontend, IR, backends',
  'Universal deployment via C99, hardware directness via RISC-V',
  'First-class developer inspection: --inspect, --tokens, --ast, --ir',
  'Blazing-fast compiler execution (< 15ms for full pipeline)',
  'Time-travel debugger with heap inspection and rewinding',
  'Rich standard library (23 headers) with zero dependencies',
  'Beginner-friendly syntax: optional semicolons, English keywords',
  'Multi-target: native, embedded RISC-V, WebAssembly, C99',
]

const cons = [
  'Ecosystem & standard library still growing vs decades-old languages',
  'Advanced memory allocations (arenas, RAII) on roadmap',
  'Native RISC-V backend uses naive stack-slot allocation',
  'No package manager yet (planned for v1.0)',
  'Self-hosting compiler not yet implemented',
  'Limited IDE support beyond VS Code extension',
  'No built-in async/await or concurrency primitives yet',
  'Documentation and tutorials still expanding',
]

const roadmap = [
  { phase: 'Phase 1: v0.1 (Current)', items: ['Lexer, Parser, AST, Scopes, Type Checker', 'TAC IR, Optimizer, C99 & RISC-V Codegen', 'IR VM, Debugger, REPL, Tutorial Mode'] },
  { phase: 'Phase 2: v0.3', items: ['Fixed arrays, Struct definitions', 'Standard File & Console I/O library', 'Enhanced standard library coverage'] },
  { phase: 'Phase 3: v0.5', items: ['Arena Allocators & Region-based memory', 'Zero-GC, leak-free dynamic data', 'Advanced memory management strategies'] },
  { phase: 'Phase 4: v0.7', items: ['LLVM IR emission', 'Clang-grade backend optimization', 'WebAssembly binary emission'] },
  { phase: 'Phase 5: v1.0', items: ['Self-hosting: GPX compiler in GPX', 'GPX Package Manager (gpm)', 'Community packages and libraries'] },
]

export default function ComparisonPage() {
  return (
    <main className="prose-custom">
      <header className="mb-8 pb-6 border-b border-[var(--border)]">
        <span className="badge badge-rose mb-4 inline-block">Comparative Analysis</span>
        <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-main)] mb-4">
          GPX vs. Industry Standards
        </h1>
        <p className="text-lg text-[var(--text-muted)] max-w-2xl">
          Detailed comparison of GPX against C, Rust, Go, Zig, and C++ across syntax,
          architecture, performance, memory management, and scalability dimensions.
        </p>
      </header>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Code2 className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Feature & Semantic Comparison Matrix
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[800px]">
            <thead>
              <tr className="border-b border-[var(--border)]">
                <th className="text-left p-3 font-semibold text-[var(--text-muted)]">Feature / Trait</th>
                <th className="text-left p-3 font-semibold text-[var(--accent)]">GPX</th>
                <th className="text-left p-3 font-semibold text-[var(--text-muted)]">C (C99/C11)</th>
                <th className="text-left p-3 font-semibold text-[var(--text-muted)]">Rust (2021)</th>
                <th className="text-left p-3 font-semibold text-[var(--text-muted)]">Go (1.22)</th>
                <th className="text-left p-3 font-semibold text-[var(--text-muted)]">Zig (0.13)</th>
              </tr>
            </thead>
            <tbody>
              {comparisonData.map((row, index) => (
                <tr key={row.feature} className={index % 2 === 0 ? 'bg-[var(--bg-surface)]' : ''}>
                  <td className="p-3 font-medium text-[var(--text-main)] border-b border-[var(--border)]">{row.feature}</td>
                  <td className="p-3 text-[var(--accent)] font-mono text-sm border-b border-[var(--border)]">{row.gpx}</td>
                  <td className="p-3 text-[var(--text-muted)] text-sm border-b border-[var(--border)]">{row.c}</td>
                  <td className="p-3 text-[var(--text-muted)] text-sm border-b border-[var(--border)]">{row.rust}</td>
                  <td className="p-3 text-[var(--text-muted)] text-sm border-b border-[var(--border)]">{row.go}</td>
                  <td className="p-3 text-[var(--text-muted)] text-sm border-b border-[var(--border)]">{row.zig}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Zap className="h-6 w-6 text-[var(--accent-green)]" aria-hidden="true" />
          Execution Speed & Raw Performance
        </h2>
        <div className="grid md:grid-cols-2 gap-6">
          <div className="card p-6">
            <h3 className="text-lg font-bold text-[var(--text-main)] mb-3 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-[var(--accent-green)]" aria-hidden="true" />
              Where GPX Excels
            </h3>
            <ul className="space-y-2 text-[var(--text-muted)]">
              <li className="flex items-start gap-2"><span className="text-[var(--accent-green)]">▸</span> No runtime tax: pure machine code, no interpreter, no GC pauses</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-green)]">▸</span> GCC optimization leverage: 30+ years of research (autovectorization, loop unrolling, cache alignment)</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-green)]">▸</span> High-performance recursion & computation: fib(20) in {'<'} 1ms matching native C</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-green)]">▸</span> Zero-cost abstractions: predictable memory layouts, no hidden overhead</li>
            </ul>
          </div>
          <div className="card p-6">
            <h3 className="text-lg font-bold text-[var(--text-main)] mb-3 flex items-center gap-2">
              <Shield className="h-5 w-5 text-[var(--accent-amber)]" aria-hidden="true" />
              Areas for Growth
            </h3>
            <ul className="space-y-2 text-[var(--text-muted)]">
              <li className="flex items-start gap-2"><span className="text-[var(--accent-amber)]">▸</span> Direct backend register allocation (naive stack slots currently)</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-amber)]">▸</span> Graph-coloring register allocator needed for bare-metal targets</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-amber)]">▸</span> SIMD/vectorization intrinsics not yet exposed</li>
              <li className="flex items-start gap-2"><span className="text-[var(--accent-amber)]">▸</span> Link-time optimization (LTO) integration pending</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Database className="h-6 w-6 text-[var(--accent-purple)]" aria-hidden="true" />
          Memory Management Comparison
        </h2>
        <div className="space-y-4">
          {[
            { lang: 'C', desc: 'Completely manual (malloc/free). Fast but source of ~70% security vulnerabilities.', color: 'rose' },
            { lang: 'Rust', desc: 'Compile-time ownership & borrow checker. Zero runtime overhead, complete safety, steep learning curve.', color: 'amber' },
            { lang: 'Go', desc: 'Managed GC. Safe & easy, but unpredictable pauses, high memory footprint, CPU overhead.', color: 'blue' },
            { lang: 'Zig', desc: 'Explicit allocators. No hidden allocations, all allocating functions require Allocator parameter.', color: 'purple' },
            { lang: 'GPX', desc: 'Current: Pure stack allocation, value semantics, zero leaks. Future: Arena/RAII model (like Zig/Nim).', color: 'green' },
          ].map((item) => (
            <div key={item.lang} className="card p-4 flex items-start gap-4">
              <span className={`${badgeByColor[item.color] || 'badge badge-blue'} flex-shrink-0`}>{item.lang}</span>
              <p className="text-[var(--text-muted)] flex-1">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Award className="h-6 w-6 text-[var(--accent)]" aria-hidden="true" />
          Pros & Cons Summary
        </h2>
        <div className="grid md:grid-cols-2 gap-6">
          <div className="card p-6">
            <h3 className="text-lg font-bold text-[var(--accent-green)] mb-4 flex items-center gap-2">
              <TrendingUp className="h-5 w-5" aria-hidden="true" />
              Advantages (Pros)
            </h3>
            <ul className="space-y-2 text-[var(--text-muted)]">
              {pros.map((pro, i) => (
                <li key={i} className="flex items-start gap-2"><span className="text-[var(--accent-green)]">▸</span> {pro}</li>
              ))}
            </ul>
          </div>
          <div className="card p-6">
            <h3 className="text-lg font-bold text-[var(--accent-rose)] mb-4 flex items-center gap-2">
              <Shield className="h-5 w-5" aria-hidden="true" />
              Current Limitations (Cons)
            </h3>
            <ul className="space-y-2 text-[var(--text-muted)]">
              {cons.map((con, i) => (
                <li key={i} className="flex items-start gap-2"><span className="text-[var(--accent-rose)]">▸</span> {con}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="mb-12">
        <h2 className="text-2xl font-bold text-[var(--text-main)] mb-6 flex items-center gap-2">
          <Globe className="h-6 w-6 text-[var(--accent-purple)]" aria-hidden="true" />
          Strategic Roadmap
        </h2>
        <div className="space-y-4">
          {roadmap.map((phase, index) => (
            <div key={phase.phase} className="card p-6">
              <div className="flex items-start gap-4">
                <span className="flex-shrink-0 w-10 h-10 rounded-xl bg-[rgba(245,197,66,0.1)] flex items-center justify-center font-bold text-[var(--accent)] text-lg">
                  {index + 1}
                </span>
                <div className="flex-1">
                  <h3 className="text-lg font-bold text-[var(--text-main)] mb-2">{phase.phase}</h3>
                  <ul className="space-y-1 text-[var(--text-muted)]">
                    {phase.items.map((item, i) => (
                      <li key={i} className="flex items-start gap-2"><span className="text-[var(--accent)]">▸</span> {item}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-[var(--bg-sidebar)] border border-[var(--border)] rounded-xl p-8 text-center">
        <h2 className="text-xl font-bold text-[var(--text-main)] mb-4">Conclusion</h2>
        <p className="text-[var(--text-muted)] max-w-2xl mx-auto">
          GPX is positioned at the intersection of <strong className="text-[var(--text-main)]">modern syntax</strong> and
          <strong className="text-[var(--text-main)]">bare-metal simplicity</strong>. By rejecting the runtime bloat of
          garbage-collected languages and the syntactic antiquity of C, it provides a clean,
          predictable foundation capable of scaling from embedded FPGA soft-cores to cloud infrastructure.
        </p>
      </section>
    </main>
  )
}