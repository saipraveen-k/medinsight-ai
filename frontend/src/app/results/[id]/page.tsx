import type { Metadata } from 'next'
import { Results } from './results'

// Results are private to whoever has the link, so keep them out of search engines.
export const metadata: Metadata = { robots: { index: false, follow: false } }

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <Results id={(await params).id} />
}
