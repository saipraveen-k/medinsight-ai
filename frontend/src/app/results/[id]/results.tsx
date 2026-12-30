'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { RangeStrip } from '@/components/range-strip'
import { CATEGORY_NAMES, deleteAnalysis, formatValue, isSample, loadAnalysis, pdfUrl, rangeText, type Analysis, type LabResult } from '@/lib/analysis'

const outside = (r: LabResult) => r.status === 'high' || r.status === 'low'
const STATUS_WORDS = { low: 'Low', high: 'High', normal: 'Within range', unknown: 'Not rated' }

export function Results({ id }: { id: string }) {
  const router = useRouter()
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [onlyOutside, setOnlyOutside] = useState(false)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let current = true
    loadAnalysis(id).then((a) => current && setAnalysis(a), (e: Error) => current && setError(e.message))
    return () => { current = false }
  }, [id])

  if (!analysis) {
    return (
      <section className="notice" aria-live="polite">
        <h1>{error ? 'We could not open these results' : 'Opening your results…'}</h1>
        {error && <><p>{error}</p><Link className="button" href="/">Choose a lab report</Link></>}
      </section>
    )
  }

  const { insights, results, score } = analysis

  async function remove() {
    try {
      await deleteAnalysis(id)
      router.push('/')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function copyQuestions() {
    await navigator.clipboard.writeText(insights.questions.join('\n'))
    setCopied(true)
  }

  return (
    <>
      <section className="verdict" data-level={score.level}>
        <h1>{insights.headline}</h1>
        <p>{insights.summary}</p>
        <p className="verdict-next">{insights.next_step}</p>
        {insights.source === 'ai' && <p className="small">The summary above was written by an AI model from your test names and numbers.</p>}
        <div className="actions">
          <a className="button" href={pdfUrl(id)} download>Download summary</a>
          {isSample(id)
            ? <Link className="button button-quiet" href="/">Use your own report</Link>
            : <button className="button button-quiet" onClick={remove}>Delete these results</button>}
        </div>
        {error && <p role="alert" className="drop-error">{error}</p>}
      </section>

      <div className="sheet">
        <section className="results">
          <div className="results-head">
            <h2>Results</h2>
            {analysis.outside_count > 0 && analysis.outside_count < results.length && (
              <label><input type="checkbox" checked={onlyOutside} onChange={(e) => setOnlyOutside(e.target.checked)} /> Only show results outside range</label>
            )}
          </div>
          {score.categories.map(({ category, total, outside: count }) => {
            const rows = results.filter((r) => r.category === category && (!onlyOutside || outside(r))).sort((a, b) => Number(outside(b)) - Number(outside(a)) || b.points - a.points)
            if (!rows.length) return null
            return (
              <section key={category} className="group">
                <h3>{CATEGORY_NAMES[category] ?? category} <span>{count ? `${count} of ${total} outside range` : 'all within range or not rated'}</span></h3>
                {rows.map((r) => <Row key={r.key} result={r} />)}
              </section>
            )
          })}
        </section>

        <aside>
          <h2>Questions to ask</h2>
          <ul>{insights.questions.map((q) => <li key={q}>{q}</li>)}</ul>
          <button className="button button-quiet" onClick={copyQuestions}>{copied ? 'Copied' : 'Copy questions'}</button>
          <p className="small">{insights.disclaimer}</p>
        </aside>
      </div>
    </>
  )
}

function Row({ result: r }: { result: LabResult }) {
  return (
    <details className="row" data-status={r.status} open={outside(r) && r.points >= 10}>
      <summary>
        <span className="row-name">{r.name}</span>
        <span className="row-value">{r.qualifier}{formatValue(r.value)} <small>{r.unit}</small></span>
        <RangeStrip value={r.value} low={r.range_min} high={r.range_max} status={r.status} />
        <span className="row-status">{r.urgent ? 'Urgent' : STATUS_WORDS[r.status]}</span>
      </summary>
      <div className="row-more">
        <p>{r.about} {r.meaning}</p>
        <p className="small">
          Range: {rangeText(r)}{r.range_source === 'typical' && ', a typical adult range because your report did not print one we could read'}.
          {' '}From your report: <q>{r.source_line}</q>
        </p>
      </div>
    </details>
  )
}
