import fs from 'fs'
import path from 'path'
import matter from 'gray-matter'
import { remark } from 'remark'
import html from 'remark-html'
import gfm from 'remark-gfm'
import { slugify, extractHeadings } from './utils'

const docsDirectory = path.join(process.cwd(), '..', 'docs')

export interface DocMetadata {
  title: string
  subtitle?: string
  badge?: string
  order?: number
  slug: string
}

export interface DocContent {
  metadata: DocMetadata
  content: string
  html: string
  headings: { level: number; text: string; slug: string }[]
}

export interface DocSidebarItem {
  title: string
  slug: string
  children?: DocSidebarItem[]
}

const docFileMap: Record<string, string> = {
  'language-spec': 'language-spec.md',
  'cli-guide': 'cli-guide.md',
}

const docTitleFallbacks: Record<string, string> = {
  'language-spec': 'Language Specification',
  'cli-guide': 'CLI & Toolchain Guide',
}

const sidebarStructure: DocSidebarItem[] = [
  {
    title: 'Getting Started',
    slug: 'getting-started',
  },
  {
    title: 'Tutorial',
    slug: 'tutorial',
  },
  {
    title: 'Language Specification',
    slug: 'language-spec',
  },
  {
    title: 'Standard Library',
    slug: 'stdlib',
  },
  {
    title: 'CLI & Toolchain',
    slug: 'cli-guide',
  },
  {
    title: 'REPL & Debugger',
    slug: 'repl-guide',
  },
  {
    title: 'Language Comparison',
    slug: 'comparison',
  },
  {
    title: 'Contributing',
    slug: 'contributing',
  },
]

export function getDocSidebar(): DocSidebarItem[] {
  return sidebarStructure
}

export function getDocSlugs(): string[] {
  return Object.keys(docFileMap)
}

export async function getDocBySlug(slug: string): Promise<DocContent | null> {
  const fileName = docFileMap[slug]
  if (!fileName) return null

  const fullPath = path.join(docsDirectory, fileName)
  if (!fs.existsSync(fullPath)) return null

  const fileContents = fs.readFileSync(fullPath, 'utf8')
  const { data, content } = matter(fileContents)
  const firstHeading = content.match(/^#\s+(.+)$/m)?.[1]?.trim()
  const body = content.replace(/^#\s+.+\r?\n+/, '')

  const processedContent = await remark()
    .use(gfm)
    .use(html, { sanitize: false })
    .process(body)
  const contentHtml = processedContent.toString()

  const headings = extractHeadings(body)

  return {
    metadata: {
      title: data.title || docTitleFallbacks[slug] || firstHeading || slug,
      subtitle: data.subtitle,
      badge: data.badge,
      order: data.order,
      slug,
    },
    content,
    html: contentHtml,
    headings,
  }
}

export async function getAllDocs(): Promise<DocContent[]> {
  const slugs = getDocSlugs()
  const docs = await Promise.all(slugs.map((slug) => getDocBySlug(slug)))
  return docs.filter((doc): doc is DocContent => doc !== null)
}