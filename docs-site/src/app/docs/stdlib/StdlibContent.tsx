'use client'

import { useMemo, useState } from 'react'
import { BookOpen, Database, Box, Zap, Cpu, Code2, Search } from 'lucide-react'

interface StdlibHeader {
  name: string
  title: string
  description: string
  functions?: string[]
  structs?: string[]
  interfaces?: string[]
  constants?: string[]
}

interface StdlibCategory {
  category: string
  id: string
  icon: typeof Cpu
  accent: string
  tint: string
  headers: StdlibHeader[]
}

const stdlibCategories: StdlibCategory[] = [
  {
    category: 'Core & System',
    id: 'core-system',
    icon: Cpu,
    accent: 'text-[var(--accent)]',
    tint: 'bg-[rgba(245,197,66,0.1)]',
    headers: [
      { name: 'io.gpx', title: 'Standard Input / Output Operations', description: 'C-compatible stream file operations and high-level UTF-8 file reading, writing, and removal helpers.', functions: ['read_file', 'write_file', 'append_file', 'file_exists', 'file_remove', 'fopen', 'fclose', 'fread', 'fwrite', 'fseek', 'ftell'] },
      { name: 'fs.gpx', title: 'File System & OOP File Wrapper', description: 'High-level file metadata helpers, safe file copying, and OOP File struct implementing the IFile interface.', functions: ['fs_exists', 'fs_file_size', 'fs_read_text', 'fs_write_text', 'fs_append_text', 'fs_copy', 'fs_remove', 'fs_is_empty'], structs: ['File'], interfaces: ['IFile'] },
      { name: 'string.gpx', title: 'String Manipulation & Conversions', description: 'String inspection, slicing, search predicates, case conversion, trimming, and integer/char conversions.', functions: ['strlen', 'substr', 'str_char_at', 'str_contains', 'str_starts_with', 'str_ends_with', 'str_index_of', 'str_concat', 'str_to_upper', 'str_to_lower', 'str_trim', 'str_replace', 'str_cmp', 'str_from_int', 'str_to_int'] },
      { name: 'math.gpx', title: 'Mathematical Functions & Constants', description: 'Floating-point trigonometry, powers, logarithms, rounding, min/max, plus PI and E constants.', functions: ['sqrt', 'pow', 'abs', 'fabs', 'floor', 'ceil', 'round', 'sin', 'cos', 'tan', 'log', 'exp', 'min', 'max'], constants: ['PI', 'E'] },
      { name: 'memory.gpx', title: 'Dynamic Heap Memory & Arenas', description: 'Explicit heap allocation (malloc, calloc, realloc, free) tracked cleanly by the IR VM leak detector.', functions: ['malloc', 'calloc', 'realloc', 'free', 'memcpy', 'memset', 'memcmp'] },
    ],
  },
  {
    category: 'Utilities & Formats',
    id: 'utilities-formats',
    icon: Database,
    accent: 'text-[var(--accent-purple)]',
    tint: 'bg-[rgba(255,159,69,0.1)]',
    headers: [
      { name: 'datetime.gpx', title: 'Date and Time Utilities', description: 'Wall-clock date calculations, ISO-8601 timestamp formatting, leap-year logic, and calendar math.', structs: ['DateTime'] },
      { name: 'json.gpx', title: 'JSON Parser & Serializer', description: 'Recursive-descent JSON AST builder, object/array navigator, and pretty string serializer.', structs: ['JsonNode'], functions: ['json_parse'] },
      { name: 'path.gpx', title: 'Cross-Platform Path Utilities', description: 'Path segment joining, basename extraction, directory lookup, and file extension checks.', functions: ['path_join', 'path_basename', 'path_dirname', 'path_extension'] },
      { name: 'time.gpx', title: 'Clocks, Sleep & Stopwatch', description: 'Millisecond and Unix-second timestamps, sleep timers, and an OOP Stopwatch benchmark helper.', structs: ['Stopwatch'], functions: ['time_now_ms', 'time_now_sec', 'sleep_ms'] },
      { name: 'random.gpx', title: 'Pseudo-Random Generator (PRNG)', description: 'Deterministic seeded RNG struct producing bounded integers, unit floats, booleans, and choices.', structs: ['RNG'] },
      { name: 'env.gpx', title: 'Environment & Process Control', description: 'Inspect environment variables, host OS platform name, or terminate cleanly.', functions: ['env_get', 'env_os_name', 'exit_process'] },
      { name: 'test.gpx', title: 'Unit Testing & Assertions', description: 'Lightweight OOP TestSuite framework providing assertions, string equality checks, and pass/fail summaries.', structs: ['TestSuite'] },
    ],
  },
  {
    category: 'DSA & Collections',
    id: 'dsa-collections',
    icon: Box,
    accent: 'text-[var(--accent-teal)]',
    tint: 'bg-[rgba(45,212,191,0.1)]',
    headers: [
      { name: 'list.gpx', title: 'Dynamic Array List', description: 'Auto-growing contiguous integer array supporting push, pop, random access, and cleanup.', functions: ['list_create', 'list_push', 'list_pop', 'list_get', 'list_set', 'list_len', 'list_free'] },
      { name: 'hashmap.gpx', title: 'Chaining Hash Map', description: 'Fast string-keyed associative map backed by DJB2 hashing and linked buckets.', functions: ['map_create', 'map_put', 'map_get', 'map_has', 'map_len'] },
      { name: 'tree.gpx', title: 'Binary Search Tree', description: 'Ordered Binary Search Tree supporting logarithmic search, insert, min, max, and cleanup.', functions: ['bst_create', 'bst_insert', 'bst_search', 'bst_min', 'bst_max'] },
      { name: 'graph.gpx', title: 'Graph & Traversal', description: 'Adjacency-matrix directed/undirected Graph supporting BFS, DFS, and degree queries.', functions: ['graph_create', 'graph_add_edge', 'graph_has_edge', 'graph_degree'] },
      { name: 'algorithms.gpx', title: 'Sorting & Searching Algorithms', description: 'In-place Quicksort, Insertion Sort, Bubble Sort, Binary Search, and array extrema helpers.', functions: ['sort_quick', 'sort_insertion', 'sort_bubble', 'search_binary', 'array_min'] },
    ],
  },
  {
    category: 'Creative & Embedded',
    id: 'creative-embedded',
    icon: Zap,
    accent: 'text-[var(--accent-green)]',
    tint: 'bg-[rgba(52,211,153,0.1)]',
    headers: [
      { name: 'draw.gpx', title: '2D Canvas & Turtle Graphics', description: 'Beginner-friendly turtle navigation, shapes, RGB pen control, and SVG / PPM image export.', functions: ['draw_init', 'draw_set_pen', 'draw_forward', 'draw_right', 'draw_circle', 'draw_render_svg', 'draw_render_ppm'] },
      { name: 'sound.gpx', title: '8-Bit Chiptune Audio Synthesizer', description: 'Software sound synthesizer generating square, sine, triangle, and sawtooth tones, arcade SFX, and WAV export.', functions: ['sound_beep', 'sound_play_note', 'sound_sfx_coin', 'sound_sfx_laser', 'sound_export_wav'] },
      { name: 'vega/bsp.gpx', title: 'VEGA RISC-V Bare-Metal HAL', description: 'Board Support Package for CDAC THEJAS32 / VEGA RISC-V processors: UART, GPIO, timers, and RV32IM telemetry.', functions: ['UART0_init', 'GPIO_set_pin_mode', 'GPIO_write_pin', 'GPIO_read_pin', 'udelay'] },
    ],
  },
]

function CategoryCard({ header, tint, accent }: { header: StdlibHeader; tint: string; accent: string }) {
  return (
    <article className="card card-hover group p-6">
      <div className="mb-4 flex items-start gap-3">
        <div className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg ${tint} transition-all duration-300 group-hover:bg-[var(--accent)]`}>
          <Code2 className={`h-5 w-5 ${accent} transition-colors group-hover:text-[#171005]`} aria-hidden="true" />
        </div>
        <div className="min-w-0 flex-1">
          <code className="code-inline text-base">{header.name}</code>
          <h3 className="mt-1 truncate font-display text-base font-bold text-[var(--text-main)]">{header.title}</h3>
        </div>
      </div>

      <p className="mb-4 text-sm leading-relaxed text-[var(--text-muted)]">{header.description}</p>

      {header.functions && header.functions.length > 0 && (
        <div className="mb-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-subtle)]">Functions</p>
          <div className="flex flex-wrap gap-1.5">
            {header.functions.slice(0, 8).map((fn) => (
              <code key={fn} className="code-inline text-xs">{fn}</code>
            ))}
            {header.functions.length > 8 && (
              <span className="code-inline text-xs text-[var(--text-subtle)]">+{header.functions.length - 8} more</span>
            )}
          </div>
        </div>
      )}

      {header.structs && header.structs.length > 0 && (
        <div className="mb-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-subtle)]">Structs</p>
          <div className="flex flex-wrap gap-1.5">
            {header.structs.map((s) => (
              <code key={s} className="code-inline text-xs">{s}</code>
            ))}
          </div>
        </div>
      )}

      {header.interfaces && header.interfaces.length > 0 && (
        <div className="mb-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-subtle)]">Interfaces</p>
          <div className="flex flex-wrap gap-1.5">
            {header.interfaces.map((i) => (
              <code key={i} className="code-inline text-xs">{i}</code>
            ))}
          </div>
        </div>
      )}

      {header.constants && header.constants.length > 0 && (
        <div>
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-subtle)]">Constants</p>
          <div className="flex flex-wrap gap-1.5">
            {header.constants.map((c) => (
              <code key={c} className="code-inline text-xs">{c}</code>
            ))}
          </div>
        </div>
      )}
    </article>
  )
}

export default function StdlibContent() {
  const [activeCategory, setActiveCategory] = useState<string>('all')
  const [query, setQuery] = useState('')

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return stdlibCategories
      .filter((cat) => activeCategory === 'all' || cat.category === activeCategory)
      .map((cat) => ({
        ...cat,
        headers: cat.headers.filter((header) => {
          if (!q) return true
          return (
            header.name.toLowerCase().includes(q) ||
            header.title.toLowerCase().includes(q) ||
            header.description.toLowerCase().includes(q) ||
            header.functions?.some((fn) => fn.toLowerCase().includes(q))
          )
        }),
      }))
      .filter((cat) => cat.headers.length > 0)
  }, [activeCategory, query])

  const totalShown = filtered.reduce((sum, cat) => sum + cat.headers.length, 0)

  return (
    <main className="prose-custom">
      <header className="mb-8 border-b border-[var(--border)] pb-6">
        <span className="badge badge-purple mb-4 inline-block">23 Headers</span>
        <h1 className="mb-4 flex items-center gap-3 font-display text-3xl font-bold text-[var(--text-main)] sm:text-4xl">
          <BookOpen className="h-8 w-8 text-[var(--accent)]" aria-hidden="true" />
          Standard Library Reference
        </h1>
        <p className="max-w-2xl text-base text-[var(--text-muted)] sm:text-lg">
          GPX ships with 23 built-in headers covering core systems programming, data structures,
          creative coding, and bare-metal embedded development — all with zero external dependencies.
        </p>
      </header>

      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Library categories">
          <button
            onClick={() => setActiveCategory('all')}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              activeCategory === 'all'
                ? 'bg-[var(--accent)] text-[#171005]'
                : 'border border-[var(--border)] bg-[var(--bg-surface)] text-[var(--text-muted)] hover:border-[var(--accent)] hover:text-[var(--text-main)]'
            }`}
            role="tab"
            aria-selected={activeCategory === 'all'}
          >
            All Headers
          </button>
          {stdlibCategories.map((cat) => {
            const Icon = cat.icon
            const active = activeCategory === cat.category
            return (
              <button
                key={cat.category}
                onClick={() => setActiveCategory(cat.category)}
                className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
                  active
                    ? 'bg-[var(--accent)] text-[#171005]'
                    : 'border border-[var(--border)] bg-[var(--bg-surface)] text-[var(--text-muted)] hover:border-[var(--accent)] hover:text-[var(--text-main)]'
                }`}
                role="tab"
                aria-selected={active}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                {cat.category}
              </button>
            )
          })}
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-subtle)]" aria-hidden="true" />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter headers or functions…"
            className="input w-full pl-9 text-sm"
            aria-label="Filter standard library entries"
          />
        </div>
      </div>

      <p className="mb-6 text-xs text-[var(--text-subtle)]">
        Showing {totalShown} of 23 headers
      </p>

      {filtered.length === 0 && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] p-8 text-center">
          <p className="text-sm text-[var(--text-muted)]">No headers match “{query}”. Try a different search term.</p>
        </div>
      )}

      {filtered.map((cat) => {
        const Icon = cat.icon
        return (
          <section key={cat.category} id={cat.id} className="mb-12 scroll-mt-24" aria-labelledby={`${cat.id}-heading`}>
            <h2 id={`${cat.id}-heading`} className="mb-6 flex items-center gap-3 border-b border-[var(--border)] pb-3 font-display text-xl font-bold text-[var(--text-main)]">
              <Icon className={`h-5 w-5 ${cat.accent}`} aria-hidden="true" />
              {cat.category}
              <span className="badge badge-blue ml-auto text-[10px]">{cat.headers.length} headers</span>
            </h2>

            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {cat.headers.map((header) => (
                <CategoryCard key={header.name} header={header} tint={cat.tint} accent={cat.accent} />
              ))}
            </div>
          </section>
        )
      })}

      <section className="rounded-2xl border border-[var(--border)] bg-[var(--bg-sidebar)] p-6 sm:p-8">
        <h2 className="mb-4 flex items-center gap-2 font-display text-xl font-bold text-[var(--text-main)]">
          <Code2 className="h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
          Usage
        </h2>
        <p className="mb-4 text-sm text-[var(--text-muted)]">
          Include any standard library header in your GPX program with the <code className="code-inline">#include</code> directive:
        </p>
        <pre className="overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--bg-code)] p-4 font-mono text-sm text-[var(--text-main)]">
          <code>{`#include <fs.gpx>
#include <json.gpx>
#include <draw.gpx>

fn main() -> int {
    fs_write_text("hello.txt", "Hello from GPX!");
    print(fs_read_text("hello.txt"));
    return 0;
}`}</code>
        </pre>
      </section>
    </main>
  )
}
