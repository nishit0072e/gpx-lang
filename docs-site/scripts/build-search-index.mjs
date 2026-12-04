#!/usr/bin/env node
// Generates public/search-index.json consumed by the site's search dialog.
// Runs automatically before `next build` (npm prebuild).

import fs from 'node:fs'
import path from 'node:path'

const root = process.cwd()
const docsDir = path.resolve(root, '..', 'docs')
const outFile = path.join(root, 'public', 'search-index.json')

function slugify(text) {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/[\s_-]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

function markdownSections(fileName, maxLevel = 3) {
  const fullPath = path.join(docsDir, fileName)
  if (!fs.existsSync(fullPath)) return []
  const content = fs.readFileSync(fullPath, 'utf8')
  const sections = []
  const headingRegex = /^(#{2,3})\s+(.+)$/gm
  let match
  while ((match = headingRegex.exec(content)) !== null) {
    const level = match[1].length
    if (level > maxLevel) continue
    const text = match[2].replace(/[*_`]/g, '').trim()
    if (!text) continue
    sections.push({ id: slugify(text), title: text, level })
  }
  return sections
}

const docs = [
  {
    slug: 'getting-started',
    title: 'Getting Started',
    description: 'Install GPX and run your first program in 60 seconds.',
    sections: [],
  },
  {
    slug: 'tutorial',
    title: '10-Minute Tutorial',
    description: 'Hands-on beginner tutorial: variables, control flow, functions, structs, stdlib.',
    sections: [
      { id: 'hello-world', title: 'The 60-Second "Hello, World!"', level: 2 },
      { id: 'variables', title: 'Variables and Basic Types', level: 2 },
      { id: 'control-flow', title: 'Control Flow', level: 2 },
      { id: 'functions', title: 'Functions', level: 2 },
      { id: 'structs-oop', title: 'Structs & Object-Oriented Programming', level: 2 },
      { id: 'stdlib', title: 'Standard Libraries', level: 2 },
      { id: 'tooling', title: 'Built-In Developer Tooling', level: 2 },
      { id: 'next-steps', title: 'Where to Go Next', level: 2 },
    ],
  },
  {
    slug: 'language-spec',
    title: 'Language Specification',
    description: 'EBNF grammar, type system, memory model, and compiler architecture.',
    sections: markdownSections('language-spec.md'),
  },
  {
    slug: 'stdlib',
    title: 'Standard Library',
    description: 'Reference for all 23 built-in GPX standard library headers.',
    sections: [
      { id: 'core-system', title: 'Core & System Headers', level: 2 },
      { id: 'utilities-formats', title: 'Utilities & Formats', level: 2 },
      { id: 'dsa-collections', title: 'DSA & Collections', level: 2 },
      { id: 'creative-embedded', title: 'Creative & Embedded', level: 2 },
    ],
  },
  {
    slug: 'cli-guide',
    title: 'CLI & Toolchain',
    description: 'Commands, flags, debugging, pipeline inspection, and code generation.',
    sections: markdownSections('cli-guide.md'),
  },
  {
    slug: 'repl-guide',
    title: 'REPL & Debugger',
    description: 'Interactive shell, time-travel debugger, memory inspector, audio synthesis.',
    sections: [
      { id: 'quick-start', title: 'Quick Start', level: 2 },
      { id: 'meta-commands', title: 'REPL Meta Commands', level: 2 },
      { id: 'core-features', title: 'Core Features & Syntax', level: 2 },
      { id: 'sound-synthesis', title: 'Interactive Sound & Audio Synthesizer', level: 2 },
      { id: 'dsa-oop', title: 'DSA & OOP in the REPL', level: 2 },
      { id: 'debugger', title: 'Real-Time Memory & Instruction Debugger', level: 2 },
      { id: 'ir-ast', title: 'Inspecting TAC IR and AST', level: 2 },
      { id: 'loading-files', title: 'Loading External Files', level: 2 },
    ],
  },
  {
    slug: 'comparison',
    title: 'Language Comparison',
    description: 'How GPX compares to C, Rust, Go, Zig, and C++ — pros, cons, and roadmap.',
    sections: [],
  },
  {
    slug: 'contributing',
    title: 'Contributing',
    description: 'Development setup, project layout, workflow, and areas to contribute.',
    sections: [
      { id: 'development-setup', title: 'Development Setup', level: 2 },
      { id: 'project-organization', title: 'Project Organization', level: 2 },
      { id: 'development-workflow', title: 'Development Workflow', level: 2 },
      { id: 'code-style', title: 'Code Style & Conventions', level: 2 },
      { id: 'areas-to-contribute', title: 'Areas to Contribute', level: 2 },
      { id: 'community', title: 'Community & Questions', level: 2 },
    ],
  },
]

fs.mkdirSync(path.dirname(outFile), { recursive: true })
fs.writeFileSync(outFile, JSON.stringify(docs, null, 2), 'utf8')

const sectionCount = docs.reduce((sum, doc) => sum + doc.sections.length, 0)
console.log(`[search] wrote ${docs.length} pages / ${sectionCount} sections -> ${path.relative(root, outFile)}`)
