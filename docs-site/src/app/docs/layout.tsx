'use client'

import { useEffect, useState } from 'react'
import { usePathname } from 'next/navigation'
import { AnimatePresence, motion } from 'framer-motion'
import { Menu } from 'lucide-react'
import { Navigation } from '@/components/Navigation'
import { DocSidebar, MobileDocSidebar } from '@/components/DocSidebar'
import { getDocSidebar } from '@/lib/docs-sidebar'

export default function DocsLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const pathname = usePathname()
  const sidebarItems = getDocSidebar()

  useEffect(() => {
    setMobileSidebarOpen(false)
  }, [pathname])

  return (
    <div className="min-h-screen bg-[var(--bg-main)]">
      <Navigation />
      <div className="pt-[72px]">
        <div className="flex">
          <aside className="sticky top-[72px] hidden h-[calc(100vh-72px)] w-72 min-w-72 overflow-y-auto border-r border-[var(--border)] bg-[var(--bg-sidebar)] p-6 lg:block">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="font-display font-semibold text-[var(--text-main)]">Documentation</h2>
              <span className="badge badge-blue text-[10px]">v0.9.1</span>
            </div>
            <DocSidebar items={sidebarItems} />
            <div className="mt-8 rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] p-4">
              <p className="text-xs leading-relaxed text-[var(--text-subtle)]">
                Fully offline. Run <code className="code-inline">gpx doc --serve</code> any time
                to open this reference locally.
              </p>
            </div>
          </aside>

          <button
            onClick={() => setMobileSidebarOpen(true)}
            className="fixed bottom-6 right-6 z-40 inline-flex items-center gap-2 rounded-full bg-[var(--accent)] px-4 py-3 text-sm font-bold text-[#171005] shadow-[0_0_30px_rgba(245,197,66,0.35)] lg:hidden"
            aria-label="Open documentation menu"
          >
            <Menu className="h-5 w-5" />
            Docs
          </button>

          <AnimatePresence>
            {mobileSidebarOpen && (
              <motion.button
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                onClick={() => setMobileSidebarOpen(false)}
                className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm md:hidden"
                aria-label="Close documentation menu"
              />
            )}
          </AnimatePresence>

          <AnimatePresence>
            {mobileSidebarOpen && (
              <MobileDocSidebar items={sidebarItems} onClose={() => setMobileSidebarOpen(false)} />
            )}
          </AnimatePresence>

          <main className="min-w-0 flex-1">
            <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-10">
              {children}
            </div>
          </main>
        </div>
      </div>
    </div>
  )
}
