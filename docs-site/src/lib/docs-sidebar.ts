export interface DocSidebarItem {
  title: string
  slug: string
  children?: DocSidebarItem[]
}

export const sidebarStructure: DocSidebarItem[] = [
  {
    title: 'Getting Started',
    slug: 'getting-started',
  },
  {
    title: 'Tutorial',
    slug: 'tutorial',
  },
  {
    title: 'Language',
    slug: 'language',
    children: [
      { title: 'Specification', slug: 'language-spec' },
      { title: 'Comparison', slug: 'comparison' },
    ],
  },
  {
    title: 'Standard Library',
    slug: 'stdlib',
  },
  {
    title: 'Tooling',
    slug: 'tooling',
    children: [
      { title: 'CLI & Toolchain', slug: 'cli-guide' },
      { title: 'REPL & Debugger', slug: 'repl-guide' },
    ],
  },
  {
    title: 'Contributing',
    slug: 'contributing',
  },
]

export function getDocSidebar(): DocSidebarItem[] {
  return sidebarStructure
}
