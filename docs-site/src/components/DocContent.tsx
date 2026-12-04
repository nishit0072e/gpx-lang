'use client'

import { useEffect, useRef } from 'react'
import { cn } from '@/lib/utils'

interface DocContentProps {
  html: string
  headings: { level: number; text: string; slug: string }[]
}

export function DocContent({ html, headings }: DocContentProps) {
  const contentRef = useRef<HTMLDivElement>(null)
  const tocRef = useRef<HTMLElement>(null)

  useEffect(() => {
    if (!contentRef.current) return

    const headingsElements = contentRef.current.querySelectorAll('h1, h2, h3')
    headingsElements.forEach((heading, index) => {
      if (headings[index]) {
        heading.id = headings[index].slug
        heading.classList.add('scroll-mt-20')
      }
    })

    const hash = window.location.hash.slice(1)
    if (hash) {
      const target = contentRef.current.querySelector(`#${CSS.escape(hash)}`)
      if (target) {
        target.scrollIntoView({ block: 'start' })
      }
    }

    const codeBlocks = contentRef.current.querySelectorAll('pre code')
    codeBlocks.forEach((block) => {
      if (!block.parentElement?.querySelector('.copy-btn')) {
        const pre = block.parentElement!
        const copyBtn = document.createElement('button')
        copyBtn.className = 'copy-btn absolute top-2 right-2 px-2 py-1 text-xs font-medium rounded bg-[var(--bg-surface)] border border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--accent)] hover:border-[var(--accent)] transition-colors'
        copyBtn.textContent = 'Copy'
        copyBtn.setAttribute('aria-label', 'Copy code')
        pre.style.position = 'relative'
        pre.appendChild(copyBtn)

        copyBtn.addEventListener('click', async () => {
          try {
            await navigator.clipboard.writeText(block.textContent || '')
            copyBtn.textContent = 'Copied!'
            copyBtn.classList.add('text-[var(--accent-green)]', 'border-[var(--accent-green)]')
            setTimeout(() => {
              copyBtn.textContent = 'Copy'
              copyBtn.classList.remove('text-[var(--accent-green)]', 'border-[var(--accent-green)]')
            }, 2000)
          } catch {
            copyBtn.textContent = 'Failed'
            setTimeout(() => {
              copyBtn.textContent = 'Copy'
            }, 2000)
          }
        })
      }
    })

    const tableWrappers = contentRef.current.querySelectorAll('table')
    tableWrappers.forEach((table) => {
      if (!table.parentElement?.classList.contains('table-wrap')) {
        const wrapper = document.createElement('div')
        wrapper.className = 'table-wrap overflow-x-auto my-6'
        table.parentNode?.insertBefore(wrapper, table)
        wrapper.appendChild(table)
      }
    })
  }, [html, headings])

  useEffect(() => {
    const handleScroll = () => {
      if (!contentRef.current || !tocRef.current) return

      const headingsElements = contentRef.current.querySelectorAll('h2, h3')
      let activeId = ''

      headingsElements.forEach((heading) => {
        const rect = heading.getBoundingClientRect()
        if (rect.top <= 100) {
          activeId = heading.id
        }
      })

      const links = tocRef.current.querySelectorAll('a')
      links.forEach((link: HTMLAnchorElement) => {
        if (link.getAttribute('href') === `#${activeId}`) {
          link.classList.add('text-[var(--accent)]', 'font-semibold')
          link.classList.remove('text-[var(--text-muted)]')
        } else {
          link.classList.remove('text-[var(--accent)]', 'font-semibold')
          link.classList.add('text-[var(--text-muted)]')
        }
      })
    }

    window.addEventListener('scroll', handleScroll, { passive: true })
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  if (headings.length === 0) {
    return (
      <div ref={contentRef} className="prose-custom" dangerouslySetInnerHTML={{ __html: html }} />
    )
  }

  const tocItems = headings.filter((h) => h.level <= 3)

  return (
    <div className="flex gap-8 lg:gap-12">
      <div className="flex-1 min-w-0">
        <div ref={contentRef} className="prose-custom" dangerouslySetInnerHTML={{ __html: html }} />
      </div>

      <aside className="hidden xl:block w-64 min-w-64 sticky top-24 h-[calc(100vh-6rem)] overflow-y-auto pr-4 border-l border-[var(--border)]">
        <nav ref={tocRef} className="space-y-1" aria-label="Table of contents">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-subtle)] mb-3 px-2">
            On this page
          </p>
          <ul className="space-y-1">
            {tocItems.map((heading) => (
              <li key={heading.slug} className={cn('pl-2', heading.level === 3 && 'pl-4')}>
                <a
                  href={`#${heading.slug}`}
                  className={cn(
                    'block py-1 px-2 rounded text-sm transition-colors border-l-2',
                    'text-[var(--text-muted)] hover:text-[var(--accent)] hover:bg-[var(--bg-hover)]',
                    'border-transparent hover:border-[var(--accent)]'
                  )}
                >
                  {heading.text}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </aside>
    </div>
  )
}