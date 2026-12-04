'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { AnimatePresence, motion } from 'framer-motion'
import { Menu, X, Sun, Moon, Search, Github } from 'lucide-react'
import { cn } from '@/lib/utils'
import { SearchDialog } from '@/components/SearchDialog'

const navItems = [
  { href: '/docs/getting-started/', label: 'Docs', match: '/docs/getting-started' },
  { href: '/docs/tutorial/', label: 'Tutorial', match: '/docs/tutorial' },
  { href: '/docs/language-spec/', label: 'Language', match: '/docs/language-spec' },
  { href: '/docs/stdlib/', label: 'Standard Library', match: '/docs/stdlib' },
  { href: '/docs/cli-guide/', label: 'CLI', match: '/docs/cli-guide' },
  { href: '/docs/comparison/', label: 'Compare', match: '/docs/comparison' },
]

function BrandMark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path d="M16 2L4 14v4l12 12 12-12V14L16 2z" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
      <path d="M16 14v12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

export function Navigation() {
  const [isScrolled, setIsScrolled] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light'>('dark')
  const pathname = usePathname()

  useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 16)
    handleScroll()
    window.addEventListener('scroll', handleScroll, { passive: true })
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  useEffect(() => {
    const isLight = document.documentElement.classList.contains('light')
    setTheme(isLight ? 'light' : 'dark')
  }, [])

  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      const typing =
        target?.tagName === 'INPUT' || target?.tagName === 'TEXTAREA' || target?.isContentEditable
      if ((event.key === '/' && !typing) || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k')) {
        event.preventDefault()
        setSearchOpen(true)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [])

  useEffect(() => {
    setMobileMenuOpen(false)
  }, [pathname])

  useEffect(() => {
    document.body.style.overflow = mobileMenuOpen ? 'hidden' : ''
    return () => {
      document.body.style.overflow = ''
    }
  }, [mobileMenuOpen])

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark'
    setTheme(next)
    localStorage.setItem('theme', next)
    document.documentElement.classList.toggle('light', next === 'light')
  }

  const isActive = (item: (typeof navItems)[number]) =>
    pathname === item.match || pathname.startsWith(item.match + '/')

  return (
    <>
      <header
        className={cn(
          'fixed left-0 right-0 top-0 z-50 h-[72px] border-b transition-all duration-300',
          isScrolled || mobileMenuOpen
            ? 'site-header-scrolled border-[var(--border)]'
            : 'site-header border-transparent'
        )}
      >
        <nav className="mx-auto flex h-full max-w-7xl items-center justify-between gap-6 px-4 sm:px-6 lg:px-8" aria-label="Main navigation">
          <div className="flex items-center gap-8">
            <Link href="/" className="group flex flex-shrink-0 items-center gap-2.5 font-display text-lg font-bold tracking-tight" aria-label="GPX home">
              <BrandMark className="h-8 w-8 text-[var(--accent)] transition-transform duration-300 group-hover:rotate-6" />
              <span className="text-[var(--text-main)] transition-colors group-hover:text-[var(--accent)]">GPX</span>
            </Link>

            <div className="hidden items-center gap-6 md:flex">
              {navItems.map((item) => {
                const active = isActive(item)
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      'relative py-2 text-[13px] font-medium transition-colors',
                      active ? 'text-[var(--text-main)]' : 'text-[var(--text-muted)] hover:text-[var(--text-main)]'
                    )}
                  >
                    {item.label}
                    {active && (
                      <motion.span
                        layoutId="nav-underline"
                        className="absolute bottom-0 left-0 right-0 h-px bg-[var(--accent)]"
                        transition={{ type: 'spring', stiffness: 500, damping: 30 }}
                      />
                    )}
                  </Link>
                )
              })}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setSearchOpen(true)}
              className="flex items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg-surface)] px-3 py-2 text-[13px] text-[var(--text-muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)]"
              aria-label="Search documentation"
            >
              <Search className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Search</span>
              <kbd className="hidden rounded border border-[var(--border)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-subtle)] lg:inline">/</kbd>
            </button>

            <button
              onClick={toggleTheme}
              className="rounded-lg border border-[var(--border)] bg-[var(--bg-surface)] p-2 text-[var(--text-muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)]"
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <a
              href="https://github.com/nishit0072e/gpx-lang"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden rounded-lg border border-[var(--border)] bg-[var(--bg-surface)] p-2 text-[var(--text-muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)] lg:block"
              aria-label="GitHub repository"
            >
              <Github className="h-4 w-4" />
            </a>

            <button
              onClick={() => setMobileMenuOpen((value) => !value)}
              className="rounded-lg border border-[var(--border)] bg-[var(--bg-surface)] p-2 text-[var(--text-main)] transition-colors hover:border-[var(--accent)] hover:text-[var(--accent)] md:hidden"
              aria-label={mobileMenuOpen ? 'Close menu' : 'Open menu'}
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </nav>
      </header>

      <AnimatePresence>
        {mobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="mobile-menu-panel fixed inset-0 top-[72px] z-40 overflow-y-auto md:hidden"
          >
            <motion.nav
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05, duration: 0.25 }}
              className="flex flex-col px-6 py-4"
              aria-label="Mobile navigation"
            >
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className={cn(
                    'flex min-h-[56px] items-center border-b border-[var(--border)] font-display text-lg font-semibold transition-colors',
                    isActive(item) ? 'text-[var(--accent)]' : 'text-[var(--text-main)] hover:text-[var(--accent)]'
                  )}
                >
                  {item.label}
                </Link>
              ))}
              <Link
                href="/docs/contributing/"
                onClick={() => setMobileMenuOpen(false)}
                className="flex min-h-[56px] items-center border-b border-[var(--border)] font-display text-lg font-semibold text-[var(--text-main)] transition-colors hover:text-[var(--accent)]"
              >
                Contributing
              </Link>
              <a
                href="https://github.com/nishit0072e/gpx-lang"
                target="_blank"
                rel="noopener noreferrer"
                className="mt-6 inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-5 py-3 text-sm font-bold text-[#171005]"
              >
                <Github className="h-4 w-4" />
                View on GitHub
              </a>
            </motion.nav>
          </motion.div>
        )}
      </AnimatePresence>

      <SearchDialog open={searchOpen} onClose={() => setSearchOpen(false)} />
    </>
  )
}
