'use client'

import { useEffect, useState } from 'react'
import { usePathname } from 'next/navigation'
import Link from 'next/link'
import { AnimatePresence, motion } from 'framer-motion'
import { ChevronRight, FileText, Folder, FolderOpen } from 'lucide-react'
import { cn } from '@/lib/utils'
import { DocSidebarItem } from '@/lib/docs-sidebar'

interface DocSidebarProps {
  items: DocSidebarItem[]
  className?: string
}

export function DocSidebar({ items, className }: DocSidebarProps) {
  const pathname = usePathname()
  const [expanded, setExpanded] = useState<Set<string>>(new Set(['language', 'tooling']))

  const isActive = (slug: string) => pathname === `/docs/${slug}` || pathname === `/docs/${slug}/` || pathname.startsWith(`/docs/${slug}/`)

  useEffect(() => {
    setExpanded((previous) => {
      const next = new Set(previous)
      for (const item of items) {
        if (item.children?.some((child) => isActive(child.slug))) {
          next.add(item.slug)
        }
      }
      return next
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname])

  const toggle = (slug: string) => {
    setExpanded((previous) => {
      const next = new Set(previous)
      if (next.has(slug)) next.delete(slug)
      else next.add(slug)
      return next
    })
  }

  const renderItem = (item: DocSidebarItem, depth: number = 0) => {
    const hasChildren = Boolean(item.children?.length)
    const isOpen = expanded.has(item.slug)

    if (hasChildren) {
      const childActive = item.children!.some((child) => isActive(child.slug))
      return (
        <div key={item.slug}>
          <button
            onClick={() => toggle(item.slug)}
            className={cn(
              'flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors',
              childActive
                ? 'text-[var(--text-main)]'
                : 'text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-main)]'
            )}
            aria-expanded={isOpen}
          >
            {isOpen ? (
              <FolderOpen className="h-4 w-4 flex-shrink-0 text-[var(--accent)]" aria-hidden="true" />
            ) : (
              <Folder className="h-4 w-4 flex-shrink-0 text-[var(--text-subtle)]" aria-hidden="true" />
            )}
            <span className="flex-1 text-left">{item.title}</span>
            <motion.span animate={{ rotate: isOpen ? 90 : 0 }} transition={{ duration: 0.2 }} className="inline-flex">
              <ChevronRight className="h-4 w-4 text-[var(--text-subtle)]" aria-hidden="true" />
            </motion.span>
          </button>
          <AnimatePresence initial={false}>
            {isOpen && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.2 }}
                className="ml-4 overflow-hidden border-l border-[var(--border)] pl-2"
              >
                {item.children!.map((child) => renderItem(child, depth + 1))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      )
    }

    const active = isActive(item.slug)
    return (
      <Link
        key={item.slug}
        href={`/docs/${item.slug}/`}
        className={cn(
          'flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors',
          active
            ? 'bg-[rgba(245,197,66,0.1)] text-[var(--accent)]'
            : 'text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-main)]'
        )}
        aria-current={active ? 'page' : undefined}
      >
        <FileText className={cn('h-4 w-4 flex-shrink-0', active ? 'text-[var(--accent)]' : 'text-[var(--text-subtle)]')} aria-hidden="true" />
        <span className="truncate">{item.title}</span>
      </Link>
    )
  }

  return (
    <nav className={cn('space-y-1', className)} aria-label="Documentation sidebar">
      {items.map((item) => renderItem(item))}
    </nav>
  )
}

export function MobileDocSidebar({ items, onClose }: { items: DocSidebarItem[]; onClose: () => void }) {
  return (
    <motion.div
      initial={{ x: '100%' }}
      animate={{ x: 0 }}
      exit={{ x: '100%' }}
      transition={{ type: 'spring', damping: 26, stiffness: 320 }}
      className="fixed inset-0 z-[60] flex flex-col border-l border-[var(--border)] bg-[var(--bg-sidebar)] md:hidden"
      role="dialog"
      aria-modal="true"
      aria-label="Documentation navigation"
    >
      <div className="flex items-center justify-between border-b border-[var(--border)] p-4">
        <h2 className="font-display font-semibold text-[var(--text-main)]">Documentation</h2>
        <button
          onClick={onClose}
          className="rounded-lg p-2 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-main)]"
          aria-label="Close sidebar"
        >
          <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4">
        <DocSidebar items={items} />
      </div>
    </motion.div>
  )
}
