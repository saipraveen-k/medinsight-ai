import type { Metadata } from 'next'
import { Atkinson_Hyperlegible_Next } from 'next/font/google'
import Link from 'next/link'
import './globals.css'

const font = Atkinson_Hyperlegible_Next({ subsets: ['latin'], variable: '--font', adjustFontFallback: false })

export const metadata: Metadata = {
  title: 'MedInsight AI: lab results in plain words',
  description: 'Upload a lab report PDF and see what each result means, shown on the range your lab printed.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={font.variable}>
      <body>
        <a className="skip" href="#main">Skip to content</a>
        <header className="top">
          <Link href="/" className="brand">
            <svg viewBox="0 0 20 28" width="17" height="24" aria-hidden>
              <rect x="1" y="0" width="18" height="8" rx="2.5" fill="currentColor" />
              <path d="M4 10h12v11a6 6 0 0 1-12 0z" fill="none" stroke="currentColor" strokeWidth="2.4" />
              <path d="M5.2 17h9.6v4a4.8 4.8 0 0 1-9.6 0z" fill="currentColor" />
            </svg>
            MedInsight
          </Link>
          <a href="https://github.com/saipraveen-k/medinsight-ai">Source on GitHub</a>
        </header>
        <main id="main">{children}</main>
        <footer className="foot">
          <p>MedInsight explains numbers. It does not diagnose and does not replace a clinician. In an emergency, call your local emergency number.</p>
          <p>Built by Team Bit Brothers.</p>
        </footer>
      </body>
    </html>
  )
}
