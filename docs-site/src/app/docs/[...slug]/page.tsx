import { Metadata } from 'next'
import { notFound } from 'next/navigation'
import Link from 'next/link'
import { getDocBySlug, getDocSlugs, getDocSidebar } from '@/lib/docs'
import { DocContent } from '@/components/DocContent'

interface Props {
  params: Promise<{ slug: string[] }>
}

export async function generateStaticParams() {
  const slugs = getDocSlugs()
  return slugs.map((slug) => ({ slug: [slug] }))
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const resolvedParams = await params
  const slug = resolvedParams.slug.join('/')
  const doc = await getDocBySlug(slug)

  if (!doc) {
    return { title: 'Page Not Found' }
  }

  return {
    title: doc.metadata.title,
    description: doc.metadata.subtitle || `Learn about ${doc.metadata.title} in GPX`,
    openGraph: {
      title: doc.metadata.title,
      description: doc.metadata.subtitle || `Learn about ${doc.metadata.title} in GPX`,
      type: 'article',
    },
  }
}

export default async function DocPage({ params }: Props) {
  const resolvedParams = await params
  const slug = resolvedParams.slug.join('/')
  const doc = await getDocBySlug(slug)

  if (!doc) {
    notFound()
  }

  const sidebar = getDocSidebar()
  const currentIndex = sidebar.findIndex((item) => item.slug === slug)
  const prevDoc = currentIndex > 0 ? sidebar[currentIndex - 1] : null
  const nextDoc = currentIndex >= 0 && currentIndex < sidebar.length - 1 ? sidebar[currentIndex + 1] : null

  return (
    <article className="prose-custom">
      <header className="mb-8 border-b border-[var(--border)] pb-6">
        {doc.metadata.badge && (
          <span className="badge badge-blue mb-4 inline-block">{doc.metadata.badge}</span>
        )}
        <h1 className="mb-4 font-display text-3xl font-bold text-[var(--text-main)] sm:text-4xl">
          {doc.metadata.title}
        </h1>
        {doc.metadata.subtitle && (
          <p className="max-w-2xl text-base text-[var(--text-muted)] sm:text-lg">{doc.metadata.subtitle}</p>
        )}
      </header>

      <DocContent html={doc.html} headings={doc.headings} />

      <nav className="mt-12 flex items-center justify-between border-t border-[var(--border)] pt-8" aria-label="Documentation navigation">
        {prevDoc ? (
          <Link
            href={`/docs/${prevDoc.slug}/`}
            className="group flex items-center gap-2 text-sm font-medium text-[var(--accent)] transition-colors hover:text-[var(--accent-hover)]"
          >
            <svg className="h-4 w-4 transition-transform group-hover:-translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            <span>Previous</span>
            <span className="text-[var(--text-muted)]">{prevDoc.title}</span>
          </Link>
        ) : (
          <span />
        )}
        {nextDoc && (
          <Link
            href={`/docs/${nextDoc.slug}/`}
            className="group flex items-center gap-2 text-right text-sm font-medium text-[var(--accent)] transition-colors hover:text-[var(--accent-hover)]"
          >
            <span>Next</span>
            <span className="text-[var(--text-muted)]">{nextDoc.title}</span>
            <svg className="h-4 w-4 transition-transform group-hover:translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        )}
      </nav>
    </article>
  )
}
