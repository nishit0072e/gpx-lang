'use client'

import { Fragment, useState, type ReactNode } from 'react'
import { motion } from 'framer-motion'
import Link from 'next/link'
import Hero3D from '@/components/Glossy3DObject'
import { Navigation } from '@/components/Navigation'
import {
  ArrowRight,
  Binary,
  BookOpen,
  BrainCircuit,
  Briefcase,
  Bug,
  Check,
  CheckCircle2,
  ChevronDown,
  CircuitBoard,
  Code2,
  Copy,
  Cpu,
  Download,
  Eye,
  FileCode2,
  Gauge,
  Github,
  Globe,
  GraduationCap,
  HeartHandshake,
  Layers,
  Lightbulb,
  MemoryStick,
  MessagesSquare,
  Palette,
  Presentation,
  ScanEye,
  Shield,
  Sparkles,
  Terminal,
  Users,
  Wand2,
  Workflow,
  Wrench,
  X,
  Zap,
} from 'lucide-react'

const stats = [
  { value: '5', label: 'Targets' },
  { value: '~40 KB', label: 'Typical binary' },
  { value: '< 1 ms', label: 'VM startup' },
  { value: '239', label: 'Tests' },
]

const targets = ['C99', 'RISC-V RV32IM', 'WebAssembly', 'IR VM', 'Native']

const pillars = [
  {
    icon: Cpu,
    title: 'Low-level without the fog',
    description:
      'Pointers, structs, unions, fixed arrays, manual memory, interfaces, generics, and zero-GC binaries. Predictable layouts, no hidden runtime tax.',
  },
  {
    icon: ScanEye,
    title: 'A compiler you can watch',
    description:
      'Tokens, AST, semantic checks, TAC IR, optimizer passes, and target emission are all one flag away. Nothing important is hidden.',
  },
  {
    icon: BookOpen,
    title: 'A toolchain that teaches',
    description:
      'REPL, time-travel debugger, searchable error codes, LSP/DAP, fmt, lint, packages, and offline docs — built for a shared lab machine.',
  },
  {
    icon: Globe,
    title: 'One source, many destinations',
    description:
      'The same program can run in the VM, compile through C99, target bare-metal RISC-V, or ship as WebAssembly. Portability is architectural.',
  },
]

const pipelineStages = [
  { label: 'Source', detail: '*.gpx', icon: FileCode2 },
  { label: 'Frontend', detail: 'tokens + AST', icon: Code2 },
  { label: 'Semantics', detail: 'types + diagnostics', icon: Shield },
  { label: 'TAC IR', detail: 'target-free', icon: Layers },
  { label: 'Optimizer', detail: 'folds + DCE', icon: Wand2 },
  { label: 'Backends', detail: 'VM · C99 · RISC-V · WASM', icon: Cpu },
]

const underTheHood = [
  {
    icon: Eye,
    title: 'Transparent stages',
    description: 'Inspect the entire pipeline with explicit flags instead of guessing what the compiler did.',
    code: '--tokens --ast --ir --opt --inspect',
  },
  {
    icon: Wand2,
    title: 'A real optimizer',
    description: 'Constant folding, algebraic simplification, and dead-code elimination happen once in target-free IR.',
    code: '10 + 20 * 2  ->  50',
  },
  {
    icon: Shield,
    title: 'Diagnostics that teach',
    description: 'Searchable error codes and “Did you mean...?” suggestions turn compiler errors into lessons.',
    code: 'error[E001] ... did you mean ...?',
  },
  {
    icon: Bug,
    title: 'Time-travel debugging',
    description: 'Step forward and rewind execution while inspecting heap memory, registers, and the call stack.',
    code: 'gpx app.gpx --debug',
  },
  {
    icon: Cpu,
    title: 'Pluggable backends',
    description: 'Emit C99, bare-metal RISC-V RV32IM, WebAssembly binary or text, or run instantly in the IR VM.',
    code: '--target riscv | wasm | wat',
  },
  {
    icon: Zap,
    title: 'No runtime tax',
    description: 'Compiled GPX has no garbage collector and no bundled interpreter. Small binaries, instant startup.',
    code: '~40 KB  ·  < 1 ms start',
  },
]

const audiences = [
  {
    icon: Sparkles,
    tag: 'Ages 10+',
    title: 'Curious kids',
    description:
      'Start with repeat loops, print, turtle graphics, and sound. The VM runs immediately, so the feedback loop stays in seconds.',
    bullets: ['Turtle art with draw.gpx', 'Melodies with sound.gpx', 'No compiler setup required'],
    href: '/docs/tutorial/',
    cta: 'Start with the tutorial',
  },
  {
    icon: GraduationCap,
    tag: 'Ages 14–22',
    title: 'Students',
    description:
      'Learn the ideas that usually stay hidden: pointers, stack frames, recursion, memory, IR, and code generation.',
    bullets: ['10-minute guided tutorial', '48+ runnable examples', 'Time-travel debugger'],
    href: '/docs/tutorial/',
    cta: 'Learn the fundamentals',
  },
  {
    icon: Presentation,
    tag: 'Higher ed',
    title: 'Teachers & colleges',
    description:
      'Run a first systems course and a compiler course with one offline toolchain. The pipeline is the lesson plan.',
    bullets: ['Deterministic VM for labs', 'Inspectable IR and diagnostics', 'Free MIT license and pilot support'],
    href: '#pilot',
    cta: 'Bring it to your class',
  },
  {
    icon: Briefcase,
    tag: 'Professional',
    title: 'Engineers',
    description:
      'Add a small, readable systems layer beside your existing stack. Inspect the generated C, use your normal debugger, ship tiny binaries.',
    bullets: ['C99 output for GCC/Clang', 'GDB, LLDB, Valgrind compatible', 'RISC-V pre-flight checks'],
    href: '/docs/cli-guide/',
    cta: 'Read the CLI guide',
  },
  {
    icon: CircuitBoard,
    tag: 'Makers',
    title: 'Embedded builders',
    description:
      'See registers and memory before you flash. GPX targets bare-metal RV32IM and ships with a VEGA/Thejas32 BSP.',
    bullets: ['Register maps with --reg', 'Memory budgets with --mem', 'GPIO and delay examples'],
    href: '/docs/cli-guide/',
    cta: 'Explore embedded targets',
  },
  {
    icon: Palette,
    tag: 'Any age',
    title: 'Lifelong learners & creators',
    description:
      'There is no age ceiling. Use the REPL, visual debugger, and audio/visual demos to make the invisible visible on camera.',
    bullets: ['Visual pipeline for demos', 'Audio and turtle graphics', 'Reproducible MIT examples'],
    href: '/docs/repl-guide/',
    cta: 'Open the REPL guide',
  },
]

type DemoTabId = 'run' | 'inspect' | 'debug'

const demoTabs: { id: DemoTabId; label: string; command: string; output: string[] }[] = [
  {
    id: 'run',
    label: 'Run',
    command: 'gpx hello.gpx --run',
    output: ['Hello, GPX!', '[Program returned: 0]'],
  },
  {
    id: 'inspect',
    label: 'Inspect',
    command: 'gpx hello.gpx --inspect',
    output: ['tokens -> AST -> semantic check', '-> TAC IR -> optimized IR', '-> C99 / RISC-V / WebAssembly'],
  },
  {
    id: 'debug',
    label: 'Debug',
    command: 'gpx hello.gpx --debug',
    output: ['> step forward / rewind', '> inspect heap, registers, call stack', '> watch the program think'],
  },
]

const interop = [
  {
    icon: Terminal,
    title: 'C',
    description:
      'Emit readable C99, compile with GCC or Clang, debug with GDB/LLDB/Valgrind, and drop the generated C into an existing build.',
  },
  {
    icon: Layers,
    title: 'C++',
    description:
      'Keep the C++ codebase you already have. Use GPX for small deterministic components or a clearer teaching layer beside it.',
  },
  {
    icon: Shield,
    title: 'Rust',
    description:
      'Different tradeoffs, same targets. Rust brings ownership guarantees and a mature ecosystem; GPX brings a smaller learning curve and a transparent pipeline.',
  },
  {
    icon: Workflow,
    title: 'Build systems',
    description:
      'Generated C works with Make, CMake, and CI. WASM output runs in browsers and Node; RISC-V output goes to bare metal.',
  },
]

const embeddedFeatures = [
  {
    icon: MemoryStick,
    title: 'Register map before flashing',
    description: 'Inspect RV32IM general-purpose registers, PC, mcycle, minstret, and peripheral state with --reg.',
  },
  {
    icon: Gauge,
    title: 'Memory budget before hardware',
    description: 'Estimate linker sections, stack, heap, and MMIO pressure with --mem so small boards stay small.',
  },
  {
    icon: CircuitBoard,
    title: 'VEGA / Thejas32 BSP',
    description: 'Bring up GPIO, delays, and board peripherals with a bundled BSP and no hidden runtime.',
  },
]

const scopes = [
  {
    icon: Code2,
    title: 'Software development',
    description:
      'CLIs, developer tools, systems utilities, WASM modules, and teaching the parts of software that usually stay abstract.',
    bullets: ['Small deterministic binaries', 'C99 and WASM deployment', 'OS, memory, and compiler courses'],
    tone: 'gold',
  },
  {
    icon: BrainCircuit,
    title: 'AI & agents',
    description:
      'Not a model-training stack. GPX is a systems substrate for simulation, sandboxes, typed IR research, and AI-assisted code you can verify.',
    bullets: ['Deterministic VM for agent simulation', 'WASM sandboxes and edge glue', 'Inspectable IR for AI tooling'],
    tone: 'teal',
  },
  {
    icon: CircuitBoard,
    title: 'Embedded making',
    description:
      'RISC-V bring-up, sensors, LED and audio demos, and classroom hardware labs where the register map is part of the lesson.',
    bullets: ['Bare-metal RV32IM', 'VEGA board support', 'Pre-flight register and memory checks'],
    tone: 'orange',
  },
]

const goodFit = [
  'Teaching systems, compilers, and embedded concepts',
  'Small CLI tools and deterministic utilities',
  'WASM experiments and browser demos',
  'RISC-V bring-up and pre-flash inspection',
  'Compiler, IR, and visualization research',
]

const notYet = [
  'Large networked services or production backends',
  'Model training or mature ML libraries',
  'OS kernels or safety-critical certification',
  'A replacement for C++ or Rust ecosystems',
  'Enterprise support and a mature package registry',
]

const communityWays = [
  {
    icon: Presentation,
    title: 'Teach',
    description:
      'Use GPX in a classroom or club. Offline docs, a deterministic VM, and inspectable IR are built for shared lab machines.',
  },
  {
    icon: Code2,
    title: 'Contribute',
    description:
      'Compiler passes, diagnostics, examples, docs, the VS Code extension, tests — there is a contribution path for every skill level.',
  },
  {
    icon: Users,
    title: 'Adopt',
    description:
      'Pilot it and tell us what breaks. Classroom and maker feedback shapes the roadmap more than feature requests in a vacuum.',
  },
  {
    icon: Palette,
    title: 'Share',
    description:
      'Make a demo, write a post, stream a build. The visual pipeline and time-travel debugger are designed to be shown.',
  },
]

const pilotTracks = [
  {
    icon: GraduationCap,
    title: 'Teachers & colleges',
    description: 'A 4–6 week module, offline lab setup, IR and debugger demos, and a free MIT license.',
    bullets: ['Lesson plan and exercises', 'Shared-machine setup guide', 'Direct feedback channel'],
  },
  {
    icon: Wrench,
    title: 'Clubs & makers',
    description: 'A RISC-V/VEGA workshop that starts in the VM and ends on real hardware when you are ready.',
    bullets: ['LED and audio demos', 'No board required on day one', 'Register map before flashing'],
  },
  {
    icon: Briefcase,
    title: 'Professionals & creators',
    description: 'An evaluation guide, interop notes, benchmark scripts, and demo assets for talks, classes, or videos.',
    bullets: ['C99 interop walkthrough', 'Benchmark and inspection scripts', 'Reproducible demo examples'],
  },
]

const pilotIncludes = [
  '60-minute onboarding call',
  'Lesson plan or demo script',
  'Office hours and a feedback channel',
  'A say in the roadmap',
  'Optional recognition for your class or club',
]

const faqs = [
  {
    question: 'Is GPX production-ready?',
    answer:
      'Not yet. GPX is v0.9.1: the core compiler, VM, debugger, and toolchain are real and tested, but the language is still stabilizing. Use it for teaching, prototypes, embedded experiments, and compiler work today. A 1.0 stability promise is the goal, not the current state.',
  },
  {
    question: 'What age is GPX for?',
    answer:
      'A curious 10-year-old with a mentor can start with repeat, print, turtle graphics, and sound. A university student can go into pointers, memory, and IR. A professional can inspect generated C or target RISC-V. The syntax stays the same; the on-ramp changes.',
  },
  {
    question: 'Do I need C or Rust experience first?',
    answer:
      'No. The VM path needs no C compiler and no prior systems experience. Pointers, manual memory, and IR are introduced gradually, and the debugger shows what is happening. If you already know C, you will recognize the mental model quickly.',
  },
  {
    question: 'Does GPX work offline?',
    answer:
      'Yes. The compiler, standard library, examples, and documentation are local. There is no telemetry and no online service in the learning path. That matters for classrooms, labs, and unreliable networks.',
  },
  {
    question: 'Does GPX replace C, C++, or Rust?',
    answer:
      'No. GPX is designed to coexist. It emits C99 that fits GCC/Clang toolchains, targets RISC-V and WebAssembly, and is honest about its current limits. First-class extern C/FFI and direct library linking are roadmap items, not finished features.',
  },
  {
    question: 'Can it run on real hardware?',
    answer:
      'Yes, on RISC-V RV32IM targets with a bare-metal backend and a VEGA/Thejas32 BSP. You can run and inspect in the VM first, check registers and memory, then emit assembly or a binary for hardware. Native desktop binaries are produced through the C99 backend.',
  },
  {
    question: 'Is it free for classrooms?',
    answer:
      'Yes. GPX is MIT licensed. The compiler, standard library, docs, examples, and tooling are open source, with no paywalled language features and no vendor lock-in. Pilot support is free for the first cohort.',
  },
  {
    question: 'What does GPX have to do with AI?',
    answer:
      'GPX is not a model-training language. It is useful for deterministic simulation, WASM sandboxes, typed IR research, edge orchestration, and teaching how inference systems work. For training and ML libraries, use Python, C++, and CUDA; use GPX where you need a small, inspectable systems layer.',
  },
  {
    question: 'How can I contribute?',
    answer:
      'Start with the contributing guide, pick a good-first-issue, or improve an example or doc. Compiler passes, diagnostics, tests, the VS Code extension, and classroom material all need help. Honest bug reports are contributions too.',
  },
]

const footerDocs = [
  { label: 'Getting Started', href: '/docs/getting-started/' },
  { label: 'Language Spec', href: '/docs/language-spec/' },
  { label: 'Standard Library', href: '/docs/stdlib/' },
  { label: 'CLI Guide', href: '/docs/cli-guide/' },
  { label: 'Tutorial', href: '/docs/tutorial/' },
  { label: 'REPL & Debugger', href: '/docs/repl-guide/' },
]

const codeExample = `#include <io.gpx>

fn main() -> int {
    print("Hello, GPX!");
    return 0;
}`

const embeddedExample = `#include <vega/bsp.gpx>

fn main() -> int {
    GPIO_set_pin_mode(31, 1);
    repeat 2 {
        GPIO_write_pin(31, 1);
        print("LED Status: ON");
        udelay(250000);
        GPIO_write_pin(31, 0);
        print("LED Status: OFF");
        udelay(250000);
    }
    return 0;
}`

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: '-80px' },
}

function SectionHeader({
  eyebrow,
  title,
  description,
  align = 'center',
  tone = 'gold',
}: {
  eyebrow: string
  title: string
  description: string
  align?: 'center' | 'left'
  tone?: 'gold' | 'teal'
}) {
  return (
    <div className={align === 'center' ? 'mx-auto mb-12 max-w-3xl text-center' : 'mb-12 max-w-3xl'}>
      <span
        className={`mb-3 inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.18em] ${
          tone === 'teal' ? 'text-[var(--accent-teal)]' : 'text-[var(--accent)]'
        }`}
      >
        <span className="h-px w-4 bg-current opacity-70" aria-hidden="true" />
        {eyebrow}
      </span>
      <h2 className="font-display text-3xl font-bold tracking-tight text-[var(--text-main)] sm:text-4xl lg:text-[2.75rem]">
        {title}
      </h2>
      <p className="mt-4 text-base leading-relaxed text-[var(--text-muted)] sm:text-lg">{description}</p>
    </div>
  )
}

function Reveal({
  children,
  delay = 0,
  className,
}: {
  children: ReactNode
  delay?: number
  className?: string
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-80px' }}
      transition={{ delay, duration: 0.55 }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export default function HomePage() {
  const [copied, setCopied] = useState(false)
  const [activeDemo, setActiveDemo] = useState<DemoTabId>('run')

  const activeDemoData = demoTabs.find((tab) => tab.id === activeDemo) ?? demoTabs[0]

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(codeExample)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="min-h-screen bg-[var(--bg-main)]">
      <Navigation />

      <main className="pt-[72px]">
        <div className="border-b border-[var(--border)] bg-[linear-gradient(90deg,rgba(245,197,66,0.08),rgba(45,212,191,0.05),transparent)]">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-2.5 text-center text-[11px] sm:flex-row sm:px-6 sm:text-left lg:px-8">
            <p className="text-[var(--text-muted)]">
              <span className="font-semibold text-[var(--accent)]">Pilot program open.</span> 10 places for teachers,
              colleges, clubs, and creators.
            </p>
            <a
              href="#pilot"
              className="inline-flex items-center gap-1 font-semibold text-[var(--accent)] transition-colors hover:text-[var(--accent-bright)]"
            >
              Request a pilot
              <ArrowRight className="h-3 w-3" aria-hidden="true" />
            </a>
          </div>
        </div>

        <section className="relative flex min-h-[calc(100svh-120px)] items-center overflow-hidden">
          <div className="absolute inset-0" aria-hidden="true">
            <div className="absolute inset-0 bg-[radial-gradient(55%_55%_at_78%_22%,rgba(245,197,66,0.12),transparent_68%),radial-gradient(45%_45%_at_18%_78%,rgba(45,212,191,0.08),transparent_70%)]" />
            <div className="absolute inset-0 opacity-60 [background-image:linear-gradient(rgba(245,197,66,0.035)_1px,transparent_1px),linear-gradient(90deg,rgba(245,197,66,0.035)_1px,transparent_1px)] [background-size:84px_84px] [mask-image:radial-gradient(ellipse_70%_60%_at_50%_45%,#000_35%,transparent_78%)]" />
            <div className="hero-3d absolute left-1/2 top-1/2 h-[540px] w-[540px] -translate-x-1/2 -translate-y-1/2 sm:h-[680px] sm:w-[680px]">
              <Hero3D />
            </div>
            <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,var(--bg-main)_0%,var(--bg-main)_45%,transparent_75%)] opacity-90" />
          </div>

          <div className="relative z-10 mx-auto w-full max-w-5xl px-4 py-20 text-center sm:px-6 sm:py-24 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
              className="mb-7 inline-flex items-center gap-2 rounded-full border border-[rgba(245,197,66,0.3)] bg-[rgba(10,10,16,0.64)] px-4 py-1.5 text-xs font-medium text-[var(--accent-bright)] backdrop-blur-md"
            >
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[var(--accent)] opacity-70" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-[var(--accent)]" />
              </span>
              v0.9.1 · Open source · MIT
            </motion.div>

            <motion.p
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05, duration: 0.55 }}
              className="mb-4 font-mono text-[10px] font-semibold uppercase tracking-[0.24em] text-[var(--text-subtle)]"
            >
              GPX — Guided Programming eXperience
            </motion.p>

            <motion.h1
              initial={{ opacity: 0, y: 22 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.08, duration: 0.7 }}
              className="mb-6 font-display text-[clamp(2.8rem,7.2vw,5.6rem)] font-extrabold leading-[0.99] tracking-[-0.045em] text-[var(--text-main)]"
            >
              <span className="block">Systems</span>
              <span className="block">programming</span>
              <span className="block text-gradient-gold animate-gradient-x [filter:drop-shadow(0_10px_38px_rgba(245,197,66,0.26))]">
                you can see.
              </span>
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.18, duration: 0.6 }}
              className="mx-auto mb-9 max-w-3xl text-lg leading-relaxed text-[var(--text-main)] opacity-80 sm:text-xl"
            >
              A statically typed systems language with native speed, a transparent TAC IR, a time-travel debugger,
              and one-command targets for C99, RISC-V, WebAssembly, and the VM. Built for the classroom, the lab, and
              the maker bench.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.26, duration: 0.6 }}
              className="mb-12 flex flex-col items-center justify-center gap-3 sm:flex-row"
            >
              <Link href="/docs/getting-started/" className="btn-primary group w-full px-8 py-4 text-base sm:w-auto">
                <span>Run your first program</span>
                <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" aria-hidden="true" />
              </Link>
              <a href="#pilot" className="btn-secondary w-full px-8 py-4 text-base sm:w-auto">
                <GraduationCap className="h-5 w-5" aria-hidden="true" />
                <span>Bring GPX to your classroom</span>
              </a>
              <a
                href="https://github.com/nishit0072e/gpx-lang"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-ghost w-full px-5 py-4 text-base sm:w-auto"
              >
                <Github className="h-5 w-5" aria-hidden="true" />
                <span>GitHub</span>
              </a>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.36, duration: 0.6 }}
              className="mx-auto grid max-w-3xl grid-cols-2 gap-4 sm:grid-cols-4"
            >
              {stats.map((stat, index) => (
                <motion.div
                  key={stat.label}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.42 + index * 0.06, duration: 0.5 }}
                  className="text-center"
                >
                  <div className="font-display text-2xl font-bold text-[var(--accent)] sm:text-3xl">{stat.value}</div>
                  <div className="mt-1 text-xs text-[var(--text-subtle)]">{stat.label}</div>
                </motion.div>
              ))}
            </motion.div>

            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7, duration: 0.6 }}
              className="mt-10 flex flex-wrap items-center justify-center gap-2"
              aria-label="Supported compilation targets"
            >
              <span className="mr-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-[var(--text-subtle)]">
                Targets
              </span>
              {targets.map((target) => (
                <span
                  key={target}
                  className="rounded-full border border-[var(--border)] bg-[rgba(255,255,255,0.02)] px-3 py-1 font-mono text-[11px] text-[var(--text-muted)]"
                >
                  {target}
                </span>
              ))}
            </motion.div>

            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.85, duration: 0.6 }}
              className="mt-6 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-[11px] text-[var(--text-subtle)]"
            >
              {['Ages 10+', 'Classrooms', 'Embedded', 'Professionals', 'Creators'].map((label) => (
                <a key={label} href="#for-everyone" className="transition-colors hover:text-[var(--accent)]">
                  {label}
                </a>
              ))}
            </motion.div>
          </div>

          <div className="absolute bottom-6 left-1/2 hidden -translate-x-1/2 text-[var(--text-subtle)] sm:block">
            <ArrowRight className="h-5 w-5 rotate-90 animate-bounce" aria-hidden="true" />
          </div>
        </section>

        <section id="what-is-gpx" className="scroll-mt-24 border-y border-[var(--border)] py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="The short answer"
              title="A real systems language. A compiler with nothing to hide."
              description="GPX (Guided Programming eXperience) is an open-source, statically typed systems language. It gives you low-level control without turning the compiler into a black box."
              align="left"
            />

            <div className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr] lg:gap-8">
              <Reveal className="rounded-2xl border border-[var(--border)] bg-[linear-gradient(160deg,rgba(245,197,66,0.06),transparent_48%),linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-7 sm:p-8">
                <p className="mb-3 font-mono text-[10px] font-semibold uppercase tracking-[0.2em] text-[var(--accent)]">
                  One-sentence version
                </p>
                <p className="font-display text-2xl font-semibold leading-snug text-[var(--text-main)] sm:text-3xl">
                  GPX is a systems language that lets you write close-to-the-metal code and watch every step between
                  your source and the machine.
                </p>
                <p className="mt-5 text-sm leading-relaxed text-[var(--text-muted)] sm:text-base">
                  Pointers, structs, unions, arrays, interfaces, generics, and zero-GC binaries are part of the
                  language. Tokens, AST, semantic checks, TAC IR, optimizations, and target code are part of the
                  experience. That combination is the point: power for professionals, visibility for learners.
                </p>
                <div className="mt-6 flex flex-wrap gap-2">
                  <span className="badge badge-blue">Statically typed</span>
                  <span className="badge badge-green">No GC</span>
                  <span className="badge badge-purple">Multi-backend</span>
                  <span className="badge badge-amber">MIT</span>
                </div>
              </Reveal>

              <Reveal delay={0.1} className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-sidebar)]">
                <div className="border-b border-[var(--border)] px-6 py-4">
                  <h3 className="font-display text-sm font-semibold text-[var(--text-main)]">At a glance</h3>
                </div>
                <dl className="divide-y divide-[var(--border)] text-sm">
                  {[
                    ['Paradigm', 'Imperative, statically typed systems'],
                    ['Memory', 'Stack and value semantics, no GC'],
                    ['Targets', 'C99 · RISC-V RV32IM · WASM · IR VM'],
                    ['Toolchain', 'REPL · debugger · LSP/DAP · fmt · lint · pkg'],
                    ['Docs', 'Offline-first, searchable, MIT'],
                    ['Status', 'v0.9.1 · 239 tests · 48+ examples'],
                  ].map(([term, detail]) => (
                    <div key={term} className="grid gap-1 px-6 py-3 sm:grid-cols-[92px_1fr] sm:gap-4">
                      <dt className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--text-subtle)]">
                        {term}
                      </dt>
                      <dd className="text-[var(--text-muted)]">{detail}</dd>
                    </div>
                  ))}
                </dl>
              </Reveal>
            </div>

            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {pillars.map((pillar, index) => (
                <motion.article
                  key={pillar.title}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.06, duration: 0.5 }}
                  className="group rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-[var(--border-bright)]"
                >
                  <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl border border-[rgba(245,197,66,0.18)] bg-[rgba(245,197,66,0.08)] text-[var(--accent)] transition-transform group-hover:scale-105">
                    <pillar.icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{pillar.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{pillar.description}</p>
                </motion.article>
              ))}
            </div>
          </div>
        </section>

        <section id="why-gpx" className="scroll-mt-24 bg-[var(--bg-sidebar)] py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid items-start gap-12 lg:grid-cols-[1.05fr_0.95fr] lg:gap-16">
              <Reveal>
                <span className="mb-3 inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.18em] text-[var(--accent)]">
                  <span className="h-px w-4 bg-current opacity-70" aria-hidden="true" />
                  Why GPX exists
                </span>
                <h2 className="font-display text-3xl font-bold tracking-tight text-[var(--text-main)] sm:text-4xl">
                  Because the machine should not be a black box.
                </h2>
                <p className="mt-4 text-base leading-relaxed text-[var(--text-muted)] sm:text-lg">
                  Most languages force a choice. Teaching languages hide the machine; production systems languages
                  hide the compiler. GPX began with a stubborn question: what if one language could be honest at both
                  ends?
                </p>
                <p className="mt-4 text-sm leading-relaxed text-[var(--text-muted)] sm:text-base">
                  Instead of wrapping a runtime around the learner, GPX exposes the actual pipeline: tokens, AST,
                  typed TAC IR, optimizations, and target code. Instead of asking professionals to give up performance,
                  it emits C99 and bare-metal RISC-V with no garbage collector.
                </p>
                <p className="mt-4 text-sm leading-relaxed text-[var(--text-muted)] sm:text-base">
                  The result is a language that a curious 12-year-old can start with <code className="code-inline">repeat</code>{' '}
                  and a college senior can finish with register maps and IR passes — without switching tools.
                </p>

                <blockquote className="mt-7 rounded-2xl border border-[rgba(245,197,66,0.22)] bg-[rgba(245,197,66,0.05)] p-5 text-sm italic leading-relaxed text-[var(--text-muted)]">
                  “Most people look at compilers and see cold, impenetrable black boxes. We looked at them and asked:
                  what if compiling code wasn&apos;t a chore, but a journey of discovery?”
                  <footer className="mt-3 not-italic text-xs text-[var(--text-subtle)]">
                    — Nishit, creator of GPX
                  </footer>
                </blockquote>

                <div className="mt-7 flex flex-wrap gap-2">
                  <span className="badge badge-green">239 tests</span>
                  <span className="badge badge-blue">48+ examples</span>
                  <span className="badge badge-purple">5 targets</span>
                  <span className="badge badge-amber">Offline docs</span>
                </div>
              </Reveal>

              <div className="space-y-4">
                {[
                  {
                    number: '01',
                    title: 'The problem',
                    body: 'Beginners get sandboxes that hide the machine. Professionals get compilers that hide everything else. The gap between “I can code” and “I understand what the computer did” is where confidence dies.',
                  },
                  {
                    number: '02',
                    title: 'The bet',
                    body: 'Transparency and performance are not opposites. A target-free IR, an inspectable optimizer, and C99/RISC-V/WASM backends can make the same language useful in a classroom and on a bench.',
                  },
                  {
                    number: '03',
                    title: 'The promise',
                    body: 'One language from the first loop to bare metal. No kiddie dialect, no magic runtime, no locked-in IDE. Just a smaller distance between the code you write and the machine that runs it.',
                  },
                ].map((item, index) => (
                  <motion.div
                    key={item.number}
                    initial={{ opacity: 0, x: 18 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true, margin: '-60px' }}
                    transition={{ delay: index * 0.08, duration: 0.5 }}
                    className="rounded-2xl border border-[var(--border)] bg-[linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-6"
                  >
                    <div className="mb-2 flex items-center gap-3">
                      <span className="font-mono text-[10px] font-bold text-[var(--accent)] opacity-80">{item.number}</span>
                      <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{item.title}</h3>
                    </div>
                    <p className="text-sm leading-relaxed text-[var(--text-muted)]">{item.body}</p>
                  </motion.div>
                ))}
              </div>
            </div>

            <div className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ['Visible beats magic', 'Every compiler stage should be inspectable, not a confidence trick.'],
                ['Predictable beats convenient', 'Static types, explicit control flow, and no GC pauses in compiled code.'],
                ['Portable beats locked-in', 'One IR, many destinations, and C99 as a universal escape hatch.'],
                ['Teachable beats impressive', 'A feature is not finished until a learner can see what it does.'],
              ].map(([title, body], index) => (
                <motion.div
                  key={title}
                  initial={{ opacity: 0, y: 18 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.05, duration: 0.45 }}
                  className="rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] p-5"
                >
                  <Lightbulb className="mb-3 h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                  <h3 className="font-display text-sm font-semibold text-[var(--text-main)]">{title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-muted)]">{body}</p>
                </motion.div>
              ))}
            </div>

            <Reveal delay={0.1} className="mt-8 rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6 sm:p-7">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="font-display text-base font-semibold text-[var(--text-main)]">Honest status: v0.9.1</p>
                  <p className="mt-1 max-w-2xl text-sm leading-relaxed text-[var(--text-muted)]">
                    GPX is not 1.0 yet. The core is real, tested, and usable today; the roadmap is public. Use it for
                    teaching, prototypes, embedded experiments, and compiler work while the language stabilizes.
                  </p>
                </div>
                <Link href="/docs/contributing/" className="btn-secondary flex-shrink-0">
                  See the roadmap
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            </Reveal>
          </div>
        </section>

        <section id="under-the-hood" className="scroll-mt-24 py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="Under the hood"
              title="The whole pipeline, one flag away."
              description="GPX is not a language with a debugging mode bolted on. Transparency is the architecture: every stage is a real, inspectable transformation."
            />

            <Reveal className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-4 sm:p-6">
              <div className="flex flex-col gap-2 lg:flex-row lg:items-stretch">
                {pipelineStages.map((stage, index) => (
                  <Fragment key={stage.label}>
                    <div className="min-w-0 flex-1 rounded-xl border border-[var(--border)] bg-[var(--bg-main)] px-4 py-4 text-center">
                      <stage.icon className="mx-auto mb-2 h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
                      <p className="font-display text-xs font-semibold text-[var(--text-main)]">{stage.label}</p>
                      <p className="mt-1 font-mono text-[10px] text-[var(--text-subtle)]">{stage.detail}</p>
                    </div>
                    {index < pipelineStages.length - 1 && (
                      <div className="flex items-center justify-center text-[var(--accent)] lg:w-5">
                        <ArrowRight className="h-4 w-4 rotate-90 lg:rotate-0" aria-hidden="true" />
                      </div>
                    )}
                  </Fragment>
                ))}
              </div>
              <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
                {['--tokens', '--ast', '--check', '--ir', '--opt', '--inspect'].map((flag) => (
                  <code
                    key={flag}
                    className="rounded-md border border-[var(--border)] bg-[var(--bg-code)] px-2.5 py-1 font-mono text-[11px] text-[var(--accent)]"
                  >
                    {flag}
                  </code>
                ))}
              </div>
            </Reveal>

            <div className="mt-6 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {underTheHood.map((item, index) => (
                <motion.article
                  key={item.title}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.05, duration: 0.45 }}
                  className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-[var(--border-bright)]"
                >
                  <div className="mb-4 inline-flex h-10 w-10 items-center justify-center rounded-xl border border-[rgba(245,197,66,0.18)] bg-[rgba(245,197,66,0.08)] text-[var(--accent)]">
                    <item.icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{item.description}</p>
                  <code className="mt-4 block overflow-x-auto rounded-lg border border-[var(--border)] bg-[var(--bg-code)] px-3 py-2 font-mono text-[11px] text-[var(--accent)]">
                    {item.code}
                  </code>
                </motion.article>
              ))}
            </div>
          </div>
        </section>

        <section id="for-everyone" className="scroll-mt-24 border-y border-[var(--border)] bg-[var(--bg-sidebar)] py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="For every age and stage"
              title="Same language. Different on-ramps."
              description="GPX does not talk down to beginners or waste the time of professionals. The syntax stays consistent; the path in changes. There is no age gate and no separate kiddie dialect."
            />

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {audiences.map((audience, index) => (
                <motion.article
                  key={audience.title}
                  initial={{ opacity: 0, y: 22 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.05, duration: 0.45 }}
                  className="group flex flex-col rounded-2xl border border-[var(--border)] bg-[linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-[var(--border-bright)] hover:shadow-[0_16px_44px_rgba(0,0,0,0.35)]"
                >
                  <div className="mb-4 flex items-center justify-between gap-3">
                    <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-[rgba(245,197,66,0.18)] bg-[rgba(245,197,66,0.08)] text-[var(--accent)]">
                      <audience.icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <span className="rounded-full border border-[rgba(245,197,66,0.24)] bg-[rgba(245,197,66,0.08)] px-2.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-[var(--accent)]">
                      {audience.tag}
                    </span>
                  </div>
                  <h3 className="font-display text-lg font-semibold text-[var(--text-main)]">{audience.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{audience.description}</p>
                  <ul className="mt-4 space-y-2">
                    {audience.bullets.map((bullet) => (
                      <li key={bullet} className="flex items-start gap-2 text-xs text-[var(--text-muted)]">
                        <Check className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-[var(--accent-green)]" aria-hidden="true" />
                        <span>{bullet}</span>
                      </li>
                    ))}
                  </ul>
                  <Link
                    href={audience.href}
                    className="mt-auto inline-flex items-center gap-1.5 pt-5 text-xs font-semibold text-[var(--accent)] transition-all hover:gap-2.5 hover:text-[var(--accent-hover)]"
                  >
                    {audience.cta}
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </motion.article>
              ))}
            </div>

            <Reveal delay={0.1} className="mt-8 rounded-2xl border border-[rgba(45,212,191,0.2)] bg-[rgba(45,212,191,0.04)] p-6 sm:p-7">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
                <div className="inline-flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl border border-[rgba(45,212,191,0.25)] bg-[rgba(45,212,191,0.1)] text-[var(--accent-teal)]">
                  <HeartHandshake className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <p className="font-display text-base font-semibold text-[var(--text-main)]">
                    A 10-year-old can draw a star. A 60-year-old can revisit pointers. A professional can inspect IR.
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-[var(--text-muted)]">
                    The pace changes, not the language. That is what makes GPX usable in a family, a classroom, a club,
                    and an engineering team without four different tools.
                  </p>
                </div>
              </div>
            </Reveal>
          </div>
        </section>

        <section id="simplest-path" className="scroll-mt-24 py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="The simplest path"
              title="From zero to running code in three steps."
              description="No IDE lock-in. No GCC requirement for the VM. No online account. Install once, write one file, and run it."
            />

            <div className="grid items-start gap-8 lg:grid-cols-[0.9fr_1.1fr] lg:gap-12">
              <Reveal>
                <div className="space-y-6">
                  {[
                    {
                      number: '01',
                      title: 'Install once',
                      body: 'Python 3.10+ is the only hard requirement for the VM path. Native and embedded targets use GCC/Clang when you want them.',
                      command: 'pip install git+https://github.com/nishit0072e/gpx-lang.git',
                    },
                    {
                      number: '02',
                      title: 'Write one file',
                      body: 'The syntax is deliberately small at the start: a function, a print, a return. Grow into pointers and structs when you are ready.',
                      command: null,
                    },
                    {
                      number: '03',
                      title: 'Run, inspect, debug',
                      body: 'Start in the VM for instant feedback. Then look at the IR, step backward through execution, or emit a native binary.',
                      command: 'gpx hello.gpx --run',
                    },
                  ].map((step) => (
                    <div key={step.number} className="flex gap-4">
                      <span className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full border border-[rgba(245,197,66,0.25)] bg-[rgba(245,197,66,0.08)] font-mono text-[11px] font-bold text-[var(--accent)]">
                        {step.number}
                      </span>
                      <div className="min-w-0">
                        <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{step.title}</h3>
                        <p className="mt-1 text-sm leading-relaxed text-[var(--text-muted)]">{step.body}</p>
                        {step.command && (
                          <code className="mt-3 block overflow-x-auto rounded-lg border border-[var(--border)] bg-[var(--bg-code)] px-3 py-2 font-mono text-[11px] text-[var(--accent)]">
                            {step.command}
                          </code>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-8 flex flex-wrap gap-3">
                  <Link href="/docs/getting-started/" className="btn-primary group">
                    Full quickstart
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden="true" />
                  </Link>
                  <a
                    href="https://github.com/nishit0072e/gpx-lang/tree/master/examples"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-secondary"
                  >
                    <FileCode2 className="h-4 w-4" aria-hidden="true" />
                    Browse 48+ examples
                  </a>
                </div>
              </Reveal>

              <Reveal delay={0.1} className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-code)] shadow-[0_24px_60px_rgba(0,0,0,0.45)]">
                <div className="flex items-center gap-3 border-b border-[var(--border)] bg-[var(--bg-sidebar)] px-4 py-3">
                  <div className="flex gap-1.5">
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-rose)]" />
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-amber)]" />
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-green)]" />
                  </div>
                  <span className="ml-2 font-mono text-xs text-[var(--text-subtle)]">hello.gpx</span>
                  <button
                    onClick={copyCode}
                    className="ml-auto inline-flex items-center gap-1.5 rounded-md border border-[var(--border)] px-2 py-1 text-[11px] font-medium text-[var(--text-muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)]"
                    aria-label="Copy code"
                  >
                    {copied ? <Check className="h-3 w-3 text-[var(--accent-green)]" /> : <Copy className="h-3 w-3" />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                </div>
                <pre className="overflow-x-auto p-6 font-mono text-[13px] leading-relaxed text-[var(--text-main)]">
                  <code>{codeExample}</code>
                </pre>
                <div className="border-t border-[var(--border)] bg-[var(--bg-sidebar)] px-4 py-3">
                  <div className="flex flex-wrap gap-1.5">
                    {demoTabs.map((tab) => (
                      <button
                        key={tab.id}
                        onClick={() => setActiveDemo(tab.id)}
                        aria-pressed={activeDemo === tab.id}
                        className={`rounded-md px-3 py-1.5 text-[11px] font-semibold transition-colors ${
                          activeDemo === tab.id
                            ? 'bg-[rgba(245,197,66,0.12)] text-[var(--accent)]'
                            : 'text-[var(--text-muted)] hover:text-[var(--text-main)]'
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>
                  <div className="mt-3 rounded-lg border border-[var(--border)] bg-[var(--bg-code)] p-4">
                    <p className="font-mono text-[11px] text-[var(--accent)]">$ {activeDemoData.command}</p>
                    <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] leading-relaxed text-[var(--text-muted)]">
                      {activeDemoData.output.join('\n')}
                    </pre>
                  </div>
                </div>
              </Reveal>
            </div>
          </div>
        </section>

        <section id="interop" className="scroll-mt-24 border-y border-[var(--border)] bg-[var(--bg-sidebar)] py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="Coexistence"
              title="A good neighbor to C, C++, and Rust."
              description="GPX is not here to erase your stack. It is designed to meet it at the C99 boundary, fit your toolchain, and stay honest about what is finished."
            />

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {interop.map((item, index) => (
                <motion.article
                  key={item.title}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.05, duration: 0.45 }}
                  className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6"
                >
                  <item.icon className="mb-4 h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
                  <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{item.description}</p>
                </motion.article>
              ))}
            </div>

            <div className="mt-6 grid gap-6 lg:grid-cols-2">
              <Reveal className="rounded-2xl border border-[rgba(245,197,66,0.22)] bg-[rgba(245,197,66,0.04)] p-7">
                <div className="flex items-center gap-3">
                  <Shield className="h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
                  <h3 className="font-display text-base font-semibold text-[var(--text-main)]">Where we are honest</h3>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-[var(--text-muted)]">
                  Today, coexistence is at the C99 and toolchain boundary. First-class extern C/FFI and direct library
                  linking are roadmap items, not finished features. We would rather say that plainly than pretend
                  otherwise.
                </p>
                <div className="mt-5 grid gap-4 sm:grid-cols-2">
                  <div>
                    <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--accent-green)]">
                      Today
                    </p>
                    <ul className="space-y-2">
                      {['C99 output', 'GCC/Clang toolchain', 'GDB/LLDB/Valgrind', 'WASM output'].map((item) => (
                        <li key={item} className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
                          <Check className="h-3.5 w-3.5 text-[var(--accent-green)]" aria-hidden="true" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--accent-purple)]">
                      Next
                    </p>
                    <ul className="space-y-2">
                      {['extern C / FFI', 'Direct library linking', 'Package ecosystem', 'More target polish'].map((item) => (
                        <li key={item} className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
                          <ArrowRight className="h-3.5 w-3.5 text-[var(--accent-purple)]" aria-hidden="true" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </Reveal>

              <Reveal delay={0.1} className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-code)]">
                <div className="flex items-center gap-3 border-b border-[var(--border)] bg-[var(--bg-sidebar)] px-4 py-3">
                  <Terminal className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                  <span className="font-mono text-xs text-[var(--text-subtle)]">C99 boundary</span>
                </div>
                <pre className="overflow-x-auto p-6 font-mono text-[12px] leading-relaxed text-[var(--text-main)]">
                  <code>{`gpx hello.gpx -o hello.c
gcc -O2 hello.c -o hello
./hello

gpx hello.gpx --target wasm --run`}</code>
                </pre>
                <div className="border-t border-[var(--border)] px-4 py-3 text-xs text-[var(--text-subtle)]">
                  Generated C is readable by design. Inspect it, ship it, or keep your existing build.
                </div>
              </Reveal>
            </div>
          </div>
        </section>

        <section id="embedded" className="scroll-mt-24 py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid items-start gap-10 lg:grid-cols-[0.95fr_1.05fr] lg:gap-14">
              <Reveal>
                <span className="mb-3 inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.18em] text-[var(--accent-teal)]">
                  <span className="h-px w-4 bg-current opacity-70" aria-hidden="true" />
                  Embedded systems
                </span>
                <h2 className="font-display text-3xl font-bold tracking-tight text-[var(--text-main)] sm:text-4xl">
                  See the silicon before you flash it.
                </h2>
                <p className="mt-4 text-base leading-relaxed text-[var(--text-muted)] sm:text-lg">
                  GPX targets bare-metal RISC-V RV32IM and ships with a VEGA/Thejas32 BSP. The same source can run in
                  the VM first, then be inspected at the register and memory level before it touches hardware.
                </p>

                <div className="mt-7 space-y-3">
                  {embeddedFeatures.map((feature) => (
                    <div key={feature.title} className="flex gap-3 rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] p-4">
                      <feature.icon className="mt-0.5 h-5 w-5 flex-shrink-0 text-[var(--accent)]" aria-hidden="true" />
                      <div>
                        <h3 className="font-display text-sm font-semibold text-[var(--text-main)]">{feature.title}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-[var(--text-muted)]">{feature.description}</p>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-6 space-y-2">
                  {[
                    'gpx led_toggle.gpx --target riscv --emit',
                    'gpx led_toggle.gpx --riscv --reg',
                    'gpx led_toggle.gpx --riscv --mem',
                  ].map((command) => (
                    <code
                      key={command}
                      className="block overflow-x-auto rounded-lg border border-[var(--border)] bg-[var(--bg-code)] px-3 py-2 font-mono text-[11px] text-[var(--accent)]"
                    >
                      {command}
                    </code>
                  ))}
                </div>

                <Link href="/docs/cli-guide/" className="btn-secondary mt-6">
                  Read the embedded workflow
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </Reveal>

              <Reveal delay={0.1} className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-code)] shadow-[0_24px_60px_rgba(0,0,0,0.45)]">
                <div className="flex items-center gap-3 border-b border-[var(--border)] bg-[var(--bg-sidebar)] px-4 py-3">
                  <div className="flex gap-1.5">
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-rose)]" />
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-amber)]" />
                    <span className="h-3 w-3 rounded-full bg-[var(--accent-green)]" />
                  </div>
                  <span className="ml-2 font-mono text-xs text-[var(--text-subtle)]">led_toggle.gpx</span>
                  <span className="ml-auto rounded-full border border-[rgba(45,212,191,0.25)] bg-[rgba(45,212,191,0.08)] px-2 py-0.5 font-mono text-[10px] text-[var(--accent-teal)]">
                    RV32IM
                  </span>
                </div>
                <pre className="overflow-x-auto p-6 font-mono text-[12px] leading-relaxed text-[var(--text-main)]">
                  <code>{embeddedExample}</code>
                </pre>
                <div className="border-t border-[var(--border)] bg-[var(--bg-sidebar)] px-4 py-3">
                  <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-[var(--text-subtle)]">
                    VM output before hardware
                  </p>
                  <p className="mt-1 font-mono text-[11px] text-[var(--text-muted)]">
                    LED Status: ON / OFF / ON / OFF
                  </p>
                </div>
              </Reveal>
            </div>
          </div>
        </section>

        <section id="scopes" className="scroll-mt-24 border-y border-[var(--border)] bg-[var(--bg-sidebar)] py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="Scope"
              title="Where GPX fits today — and where it doesn't."
              description="A language earns trust by being clear about its boundaries. GPX is useful now for specific work, and it is not the right tool for everything."
            />

            <div className="grid gap-4 lg:grid-cols-3">
              {scopes.map((scope, index) => (
                <motion.article
                  key={scope.title}
                  initial={{ opacity: 0, y: 22 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.06, duration: 0.45 }}
                  className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6"
                >
                  <div className="mb-4 flex items-center justify-between gap-3">
                    <scope.icon
                      className={`h-5 w-5 ${
                        scope.tone === 'teal'
                          ? 'text-[var(--accent-teal)]'
                          : scope.tone === 'orange'
                            ? 'text-[var(--accent-purple)]'
                            : 'text-[var(--accent)]'
                      }`}
                      aria-hidden="true"
                    />
                    <span className="rounded-full border border-[var(--border)] bg-[var(--bg-main)] px-2.5 py-1 font-mono text-[10px] uppercase tracking-[0.12em] text-[var(--text-subtle)]">
                      {scope.title === 'AI & agents' ? 'Not a training stack' : 'Good fit today'}
                    </span>
                  </div>
                  <h3 className="font-display text-lg font-semibold text-[var(--text-main)]">{scope.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{scope.description}</p>
                  <ul className="mt-4 space-y-2">
                    {scope.bullets.map((bullet) => (
                      <li key={bullet} className="flex items-start gap-2 text-xs text-[var(--text-muted)]">
                        <Check className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-[var(--accent-green)]" aria-hidden="true" />
                        <span>{bullet}</span>
                      </li>
                    ))}
                  </ul>
                </motion.article>
              ))}
            </div>

            <div className="mt-6 grid gap-4 lg:grid-cols-2">
              <Reveal className="rounded-2xl border border-[rgba(52,211,153,0.22)] bg-[rgba(52,211,153,0.04)] p-6">
                <h3 className="flex items-center gap-2 font-display text-base font-semibold text-[var(--accent-green)]">
                  <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                  Good fit today
                </h3>
                <ul className="mt-4 space-y-2.5">
                  {goodFit.map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm text-[var(--text-muted)]">
                      <Check className="mt-0.5 h-4 w-4 flex-shrink-0 text-[var(--accent-green)]" aria-hidden="true" />
                      {item}
                    </li>
                  ))}
                </ul>
              </Reveal>

              <Reveal delay={0.1} className="rounded-2xl border border-[rgba(248,113,113,0.22)] bg-[rgba(248,113,113,0.04)] p-6">
                <h3 className="flex items-center gap-2 font-display text-base font-semibold text-[var(--accent-rose)]">
                  <X className="h-5 w-5" aria-hidden="true" />
                  Not the right tool yet
                </h3>
                <ul className="mt-4 space-y-2.5">
                  {notYet.map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm text-[var(--text-muted)]">
                      <X className="mt-0.5 h-4 w-4 flex-shrink-0 text-[var(--accent-rose)]" aria-hidden="true" />
                      {item}
                    </li>
                  ))}
                </ul>
              </Reveal>
            </div>

            <Reveal delay={0.1} className="mx-auto mt-6 max-w-4xl text-center">
              <p className="text-sm leading-relaxed text-[var(--text-muted)]">
                Choose GPX when you want transparency, tiny deterministic binaries, and a direct path to RISC-V.
                Choose C, Rust, or Python when you need mature libraries, ownership guarantees, or ML tooling.
                Those are not contradictions; they are different jobs.
              </p>
            </Reveal>
          </div>
        </section>

        <section id="community" className="scroll-mt-24 py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="Community"
              title="Open source is the point."
              description="GPX is MIT licensed. The compiler, standard library, docs, examples, and tooling are open. There is no telemetry, no paywalled language feature, and no lock-in."
            />

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {communityWays.map((way, index) => (
                <motion.article
                  key={way.title}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.05, duration: 0.45 }}
                  className="rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-6"
                >
                  <way.icon className="mb-4 h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
                  <h3 className="font-display text-base font-semibold text-[var(--text-main)]">{way.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{way.description}</p>
                </motion.article>
              ))}
            </div>

            <Reveal className="mt-6 rounded-2xl border border-[var(--border)] bg-[linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-6 sm:p-7">
              <div className="grid grid-cols-2 gap-6 text-center sm:grid-cols-3 lg:grid-cols-6">
                {[
                  ['48+', 'Examples'],
                  ['239', 'Tests'],
                  ['23', 'Stdlib headers'],
                  ['5', 'Targets'],
                  ['0', 'Runtime deps'],
                  ['MIT', 'License'],
                ].map(([value, label]) => (
                  <div key={label}>
                    <div className="font-display text-2xl font-bold text-[var(--accent)]">{value}</div>
                    <div className="mt-1 text-[10px] uppercase tracking-[0.14em] text-[var(--text-subtle)]">{label}</div>
                  </div>
                ))}
              </div>
            </Reveal>

            <Reveal delay={0.1} className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <a
                href="https://github.com/nishit0072e/gpx-lang"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
              >
                <Github className="h-4 w-4" aria-hidden="true" />
                Star and explore
              </a>
              <a
                href="https://github.com/nishit0072e/gpx-lang/discussions"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-secondary"
              >
                <MessagesSquare className="h-4 w-4" aria-hidden="true" />
                Join the discussion
              </a>
              <Link href="/docs/contributing/" className="btn-secondary">
                <Code2 className="h-4 w-4" aria-hidden="true" />
                Contribute
              </Link>
            </Reveal>
          </div>
        </section>

        <section id="pilot" className="relative scroll-mt-24 overflow-hidden border-y border-[var(--border)] py-20 sm:py-28">
          <div className="absolute inset-0" aria-hidden="true">
            <div className="absolute inset-0 bg-[radial-gradient(55%_60%_at_50%_0%,rgba(245,197,66,0.12),transparent_70%),radial-gradient(45%_45%_at_85%_85%,rgba(45,212,191,0.08),transparent_70%)]" />
            <div className="absolute inset-0 opacity-40 [background-image:linear-gradient(rgba(245,197,66,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(245,197,66,0.03)_1px,transparent_1px)] [background-size:72px_72px] [mask-image:radial-gradient(ellipse_70%_70%_at_50%_40%,#000_30%,transparent_80%)]" />
          </div>

          <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="Pilot program"
              title="Pilot GPX with your class, club, or team."
              description="We are inviting 10 pilot partners for the next cohort: teachers, colleges, clubs, and creators. You get a guided setup and a direct line to the maintainer. You give us honest feedback and a real-world stress test."
            />

            <div className="grid gap-4 lg:grid-cols-3">
              {pilotTracks.map((track, index) => (
                <motion.article
                  key={track.title}
                  initial={{ opacity: 0, y: 22 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, margin: '-50px' }}
                  transition={{ delay: index * 0.06, duration: 0.45 }}
                  className="flex flex-col rounded-2xl border border-[var(--border)] bg-[linear-gradient(180deg,var(--bg-surface),var(--bg-sidebar))] p-6"
                >
                  <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl border border-[rgba(245,197,66,0.2)] bg-[rgba(245,197,66,0.08)] text-[var(--accent)]">
                    <track.icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-lg font-semibold text-[var(--text-main)]">{track.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">{track.description}</p>
                  <ul className="mt-4 space-y-2">
                    {track.bullets.map((bullet) => (
                      <li key={bullet} className="flex items-start gap-2 text-xs text-[var(--text-muted)]">
                        <Check className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-[var(--accent-green)]" aria-hidden="true" />
                        <span>{bullet}</span>
                      </li>
                    ))}
                  </ul>
                </motion.article>
              ))}
            </div>

            <Reveal delay={0.1} className="mt-6 overflow-hidden rounded-3xl border border-[rgba(245,197,66,0.24)] bg-[linear-gradient(145deg,rgba(245,197,66,0.08),var(--bg-surface)_45%,var(--bg-sidebar)_96%)]">
              <div className="grid gap-8 p-7 sm:p-9 lg:grid-cols-[1.05fr_0.95fr] lg:gap-12">
                <div>
                  <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-[rgba(245,197,66,0.25)] bg-[rgba(245,197,66,0.08)] px-3 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">
                    <Sparkles className="h-3 w-3" aria-hidden="true" />
                    Next cohort · 10 places
                  </div>
                  <h3 className="font-display text-2xl font-bold tracking-tight text-[var(--text-main)]">
                    What a pilot includes
                  </h3>
                  <ul className="mt-5 grid gap-3 sm:grid-cols-2">
                    {pilotIncludes.map((item) => (
                      <li key={item} className="flex items-start gap-2 text-sm text-[var(--text-muted)]">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 flex-shrink-0 text-[var(--accent-green)]" aria-hidden="true" />
                        {item}
                      </li>
                    ))}
                  </ul>
                  <p className="mt-5 text-xs leading-relaxed text-[var(--text-subtle)]">
                    No fees. No lock-in. No obligation to adopt. The goal is to learn what works in a real classroom,
                    club, or evaluation, and to fix what doesn&apos;t.
                  </p>
                </div>

                <div className="flex flex-col justify-center rounded-2xl border border-[var(--border)] bg-[var(--bg-main)] p-6">
                  <h3 className="font-display text-lg font-semibold text-[var(--text-main)]">Request a pilot</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">
                    Tell us who you teach, the class or club size, the hardware you have, and your timeline. We will
                    reply with a plan and a setup path.
                  </p>
                  <div className="mt-5 flex flex-col gap-2.5">
                    <a
                      href="https://github.com/nishit0072e/gpx-lang/discussions"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn-primary group w-full"
                    >
                      Start a pilot conversation
                      <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden="true" />
                    </a>
                    <Link href="/docs/tutorial/" className="btn-secondary w-full">
                      <BookOpen className="h-4 w-4" aria-hidden="true" />
                      Try the tutorial first
                    </Link>
                    <a
                      href="https://github.com/nishit0072e/gpx-lang/releases"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn-ghost w-full"
                    >
                      <Download className="h-4 w-4" aria-hidden="true" />
                      Download the latest release
                    </a>
                  </div>
                </div>
              </div>
            </Reveal>
          </div>
        </section>

        <section id="faq" className="scroll-mt-24 py-20 sm:py-24">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <SectionHeader
              eyebrow="FAQ"
              title="The questions teachers and professionals ask first."
              description="Short answers, no marketing fog. If your question is not here, open a discussion and ask it directly."
            />

            <div className="mx-auto max-w-3xl space-y-3">
              {faqs.map((faq) => (
                <details
                  key={faq.question}
                  className="faq-item group rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] px-5 py-4 transition-colors open:border-[rgba(245,197,66,0.35)]"
                >
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-display text-sm font-semibold text-[var(--text-main)]">
                    <span>{faq.question}</span>
                    <ChevronDown className="faq-chevron h-4 w-4 flex-shrink-0 text-[var(--accent)] transition-transform duration-200" aria-hidden="true" />
                  </summary>
                  <p className="mt-3 text-sm leading-relaxed text-[var(--text-muted)]">{faq.answer}</p>
                </details>
              ))}
            </div>

            <Reveal delay={0.1} className="mx-auto mt-8 max-w-3xl text-center">
              <a
                href="https://github.com/nishit0072e/gpx-lang/discussions"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--accent)] transition-colors hover:text-[var(--accent-hover)]"
              >
                Ask a question in Discussions
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </a>
            </Reveal>
          </div>
        </section>

        <section className="relative overflow-hidden py-20 sm:py-28">
          <div className="absolute inset-0" aria-hidden="true">
            <div className="absolute -left-24 top-0 h-96 w-96 rounded-full bg-[var(--accent)] opacity-10 blur-[90px]" />
            <div className="absolute -right-24 bottom-0 h-80 w-80 rounded-full bg-[var(--accent-teal)] opacity-10 blur-[90px]" />
          </div>
          <div className="relative mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
            <motion.div {...fadeUp}>
              <span className="mb-3 inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.18em] text-[var(--accent)]">
                <span className="h-px w-4 bg-current opacity-70" aria-hidden="true" />
                Get started
              </span>
              <h2 className="font-display text-3xl font-bold tracking-tight text-[var(--text-main)] sm:text-4xl lg:text-5xl">
                The best way to understand GPX is to run it.
              </h2>
              <p className="mx-auto mt-4 mb-9 max-w-2xl text-base leading-relaxed text-[var(--text-muted)] sm:text-lg">
                One install. One file. One command. Then look inside the pipeline, step backward through execution,
                or emit a binary for the machine in front of you.
              </p>
              <div className="flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link href="/docs/getting-started/" className="btn-primary group w-full px-8 py-4 text-base sm:w-auto">
                  <Binary className="h-5 w-5" aria-hidden="true" />
                  <span>Install GPX</span>
                  <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" aria-hidden="true" />
                </Link>
                <a href="#pilot" className="btn-secondary w-full px-8 py-4 text-base sm:w-auto">
                  <GraduationCap className="h-5 w-5" aria-hidden="true" />
                  <span>Bring it to your classroom</span>
                </a>
              </div>
              <div className="mt-8 inline-flex items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg-code)] px-4 py-2 font-mono text-[11px] text-[var(--text-muted)]">
                <Terminal className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" />
                gpx hello.gpx --run
              </div>
              <div className="mt-8 flex flex-wrap items-center justify-center gap-5 text-xs text-[var(--text-subtle)]">
                <span className="flex items-center gap-1.5">
                  <Code2 className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" /> MIT License
                </span>
                <span className="flex items-center gap-1.5">
                  <Globe className="h-4 w-4 text-[var(--accent-purple)]" aria-hidden="true" /> Cross-platform
                </span>
                <span className="flex items-center gap-1.5">
                  <Zap className="h-4 w-4 text-[var(--accent-teal)]" aria-hidden="true" /> Zero runtime deps
                </span>
              </div>
            </motion.div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--border)]">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="mb-12 grid gap-10 md:grid-cols-4">
            <div className="md:col-span-2">
              <Link href="/" className="mb-4 flex items-center gap-2.5 font-display text-xl font-bold text-[var(--text-main)]">
                <svg className="h-8 w-8 text-[var(--accent)]" viewBox="0 0 32 32" fill="none" aria-hidden="true">
                  <path d="M16 2L4 14v4l12 12 12-12V14L16 2z" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
                  <path d="M16 14v12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
                GPX
              </Link>
              <p className="max-w-sm text-sm leading-relaxed text-[var(--text-muted)]">
                Guided Programming eXperience — an open-source systems language with bare-metal speed, transparent
                compilation, and time-travel debugging. Built to be understood, not just used.
              </p>
              <div className="mt-5 flex flex-wrap gap-2">
                <span className="badge badge-green">MIT</span>
                <span className="badge badge-blue">Offline-first</span>
                <span className="badge badge-purple">Classroom-ready</span>
              </div>
            </div>
            <div>
              <h4 className="mb-4 font-display text-sm font-semibold text-[var(--text-main)]">Documentation</h4>
              <ul className="space-y-2 text-sm">
                {footerDocs.map((doc) => (
                  <li key={doc.href}>
                    <Link href={doc.href} className="text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]">
                      {doc.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="mb-4 font-display text-sm font-semibold text-[var(--text-main)]">Community</h4>
              <ul className="space-y-2 text-sm">
                <li>
                  <a
                    href="https://github.com/nishit0072e/gpx-lang"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]"
                  >
                    <Github className="h-4 w-4" aria-hidden="true" /> GitHub
                  </a>
                </li>
                <li>
                  <a
                    href="https://github.com/nishit0072e/gpx-lang/issues"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]"
                  >
                    Report Issues
                  </a>
                </li>
                <li>
                  <a
                    href="https://github.com/nishit0072e/gpx-lang/discussions"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]"
                  >
                    Discussions
                  </a>
                </li>
                <li>
                  <Link href="#pilot" className="text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]">
                    Pilot program
                  </Link>
                </li>
                <li>
                  <Link href="/docs/contributing/" className="text-[var(--text-muted)] transition-colors hover:text-[var(--accent)]">
                    Contribute
                  </Link>
                </li>
              </ul>
            </div>
          </div>
          <div className="flex flex-col items-center justify-between gap-4 border-t border-[var(--border)] pt-8 sm:flex-row">
            <p className="text-xs text-[var(--text-subtle)]">
              MIT Licensed &middot; Copyright &copy; 2026 Nishit (@nishit0072e)
            </p>
            <a
              href="https://github.com/nishit0072e/gpx-lang"
              target="_blank"
              rel="noopener noreferrer"
              className="text-[var(--text-subtle)] transition-colors hover:text-[var(--accent)]"
              aria-label="GitHub"
            >
              <Github className="h-5 w-5" />
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
