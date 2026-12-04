import { Metadata } from 'next'
import StdlibContent from './StdlibContent'

export const metadata: Metadata = {
  title: 'Standard Library',
  description: 'Complete reference for all 23 built-in GPX standard library headers: I/O, data structures, graphics, audio, embedded, and more.',
}

export default function StdlibPage() {
  return <StdlibContent />
}
