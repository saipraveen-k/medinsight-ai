'use client'

import { useRouter } from 'next/navigation'
import { useRef, useState } from 'react'
import { fileProblem, uploadReport } from '@/lib/analysis'

export function Upload() {
  const router = useRouter()
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [over, setOver] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function send(file: File | undefined) {
    if (!file || busy) return
    const problem = fileProblem(file)
    setError(problem)
    if (problem) return
    setBusy(true)
    try {
      const analysis = await uploadReport(file)
      router.push(`/results/${analysis.id}`)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  return (
    <div
      className="drop" data-over={over || undefined}
      onDragOver={(e) => { e.preventDefault(); setOver(true) }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); send(e.dataTransfer.files[0]) }}
    >
      <button className="button" disabled={busy} onClick={() => input.current?.click()}>
        {busy ? 'Reading your report…' : 'Choose a lab report'}
      </button>
      <p>or drop a PDF here, up to 10 MB</p>
      <input
        ref={input} type="file" accept="application/pdf,.pdf" hidden
        onChange={(e) => { send(e.target.files?.[0]); e.target.value = '' }}
      />
      <p className="drop-error" role="alert">{error}</p>
    </div>
  )
}
