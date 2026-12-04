import type { Metadata, Viewport } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: {
    default: 'GPX — Guided Programming eXperience',
    template: '%s | GPX',
  },
  description: 'Open-source, statically-typed systems language with bare-metal performance, transparent TAC IR compilation, time-travel debugging, and native, RISC-V, WebAssembly, and C99 backends.',
  keywords: ['GPX', 'programming language', 'systems programming', 'compiler', 'RISC-V', 'WebAssembly', 'TAC IR'],
  authors: [{ name: 'Nishit', url: 'https://github.com/nishit0072e' }],
  creator: 'Nishit (@nishit0072e)',
  publisher: 'GPX Language',
  robots: 'index, follow',
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://gpx-lang.org',
    title: 'GPX — Guided Programming eXperience',
    description: 'Open-source, multi-backend systems language with bare-metal speed, transparent TAC IR, and time-travel debugging.',
    siteName: 'GPX Language',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'GPX — Guided Programming eXperience',
    description: 'Open-source, multi-backend systems language with bare-metal speed, transparent TAC IR, and time-travel debugging.',
  },
  icons: {
    icon: '/icon.svg',
    shortcut: '/icon.svg',
  },
}

export const viewport: Viewport = {
  themeColor: '#08080d',
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5,
}

const themeScript = `(() => {
  try {
    const saved = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const theme = saved || (prefersDark ? 'dark' : 'light');
    document.documentElement.classList.toggle('light', theme === 'light');
  } catch (e) {}
})();`

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-screen bg-[var(--bg-main)] text-[var(--text-main)] antialiased">
        {children}
      </body>
    </html>
  )
}
