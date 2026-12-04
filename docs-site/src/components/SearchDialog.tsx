'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { AnimatePresence, motion } from 'framer-motion'
import { Search, FileText, CornerDownLeft, X } from 'lucide-react'

interface SearchSection {
  id: string
  title: string
  level: number
}

interface SearchDoc {
  slug: string
  title: string
  description?: string
  sections: SearchSection[]
}

interface SearchResult {
  href: string
  page: string
  title: string
}

export function SearchDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const router = useRouter()
  const inputRef = useRef<HTMLInputElement>(null)
  const [query, setQuery] = useState('')
  const [index, setIndex] = useState<SearchDoc[] | null>(null)
  const [active, setActive] = useState(0)

  useEffect(() => {
    if (!open) return
    const timer = window.setTimeout(() => inputRef.current?.focus(), 60)
    return () => window.clearTimeout(timer)
  }, [open])

  useEffect(() => {
    if (!open || index !== null) return
    let cancelled = false
    fetch('/search-index.json')
      .then((res) => (res.ok ? res.json() : []))
      .then((data: SearchDoc[]) => {
        if (!cancelled) setIndex(data)
      })
      .catch(() => {
        if (!cancelled) setIndex([])
      })
    return () => {
      cancelled = true
    }
  }, [open, index])

  useEffect(() => {
    if (open) {
      setQuery('')
      setActive(0)
    }
  }, [open])

  const results: SearchResult[] = (() => {
    const q = query.trim().toLowerCase()
    if (!q || !index) return []
    const out: SearchResult[] = []
    for (const doc of index) {
      const pageMatch = doc.title.toLowerCase().includes(q)
      if (pageMatch) {
        out.push({ href: `/docs/${doc.slug}/`, page: doc.title, title: doc.description || 'Overview' })
      }
      for (const section of doc.sections) {
        if (section.title.toLowerCase().includes(q)) {
          out.push({
            href: `/docs/${doc.slug}/#${section.id}`,
            page: doc.title,
            title: section.title,
          })
        }
        if (out.length >= 40) break
      }
      if (out.length >= 40) break
    }
    return out
  })()

  const go = useCallback(
    (href: string) => {
      onClose()
      router.push(href)
    },
    [onClose, router]
  )

  useEffect(() => {
    if (!open) return
    const handler = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        onClose()
      } else if (event.key === 'ArrowDown') {
        event.preventDefault()
        setActive((value) => Math.min(value + 1, Math.max(results.length - 1, 0)))
      } else if (event.key === 'ArrowUp') {
        event.preventDefault()
        setActive((value) => Math.max(value - 1, 0))
      } else if (event.key === 'Enter' && results[active]) {
        event.preventDefault()
        go(results[active].href)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [open, results, active, go, onClose])

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.15 }}
          className="fixed inset-0 z-[80] flex items-start justify-center bg-black/60 px-4 pt-[12vh] backdrop-blur-sm"
          onClick={onClose}
          role="presentation"
        >
          <motion.div
            initial={{ opacity: 0, y: -12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.98 }}
            transition={{ duration: 0.18 }}
            className="w-full max-w-xl overflow-hidden rounded-2xl border border-[var(--border-bright)] bg-[var(--bg-sidebar)] shadow-[0_30px_80px_rgba(0,0,0,0.6)]"
            onClick={(event) => event.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Search documentation"
          >
            <div className="flex items-center gap-3 border-b border-[var(--border)] px-4">
              <Search className="h-5 w-5 flex-shrink-0 text-[var(--accent)]" aria-hidden="true" />
              <input
                ref={inputRef}
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value)
                  setActive(0)
                }}
                placeholder="Search documentation…"
                className="h-14 flex-1 bg-transparent text-base text-[var(--text-main)] outline-none placeholder:text-[var(--text-subtle)]"
                aria-label="Search documentation"
              />
              <button
                onClick={onClose}
                className="rounded-md p-1 text-[var(--text-subtle)] transition-colors hover:text-[var(--text-main)]"
                aria-label="Close search"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="max-h-[52vh] overflow-y-auto p-2">
              {query.trim() === '' && (
                <p className="px-3 py-6 text-sm text-[var(--text-subtle)]">
                  Search pages and sections across the GPX documentation.
                </p>
              )}
              {query.trim() !== '' && results.length === 0 && (
                <p className="px-3 py-6 text-sm text-[var(--text-subtle)]">
                  {index === null ? 'Loading search index…' : `No results for “${query.trim()}”.`}
                </p>
              )}
              {results.map((result, i) => (
                <button
                  key={`${result.href}-${i}`}
                  onClick={() => go(result.href)}
                  onMouseEnter={() => setActive(i)}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition-colors ${
                    i === active
                      ? 'bg-[rgba(245,197,66,0.1)] text-[var(--text-main)]'
                      : 'text-[var(--text-muted)] hover:bg-[var(--bg-hover)]'
                  }`}
                >
                  <FileText
                    className={`h-4 w-4 flex-shrink-0 ${i === active ? 'text-[var(--accent)]' : 'text-[var(--text-subtle)]'}`}
                    aria-hidden="true"
                  />
                  <span className="min-w-0 flex-1 truncate text-sm">{result.title}</span>
                  <span className="flex-shrink-0 text-xs text-[var(--text-subtle)]">{result.page}</span>
                  {i === active && <CornerDownLeft className="h-3.5 w-3.5 flex-shrink-0 text-[var(--accent)]" aria-hidden="true" />}
                </button>
              ))}
            </div>

            <div className="flex items-center justify-between border-t border-[var(--border)] px-4 py-2 text-[11px] text-[var(--text-subtle)]">
              <span>Navigate with ↑ ↓ · Enter to open</span>
              <span className="rounded border border-[var(--border)] px-1.5 py-0.5 font-mono">esc</span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
