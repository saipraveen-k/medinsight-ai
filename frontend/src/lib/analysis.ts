export type Status = 'low' | 'normal' | 'high' | 'unknown'
export type Level = 'clear' | 'low' | 'medium' | 'high' | 'urgent'

export interface LabResult {
  key: string
  name: string
  category: string
  value: number
  qualifier: string | null
  unit: string
  range_min: number | null
  range_max: number | null
  range_source: 'report' | 'typical' | 'none'
  status: Status
  severity: 'none' | 'mild' | 'moderate' | 'marked'
  points: number
  urgent: boolean
  about: string
  meaning: string
  source_line: string
}

export interface Analysis {
  id: string
  results: LabResult[]
  outside_count: number
  score: { value: number; level: Level; categories: { category: string; total: number; outside: number }[] }
  insights: { headline: string; summary: string; questions: string[]; next_step: string; source: 'rules' | 'ai'; disclaimer: string }
}

export const SAMPLES = [
  { id: 'metabolic-panel', name: 'Metabolic panel', note: '11 results, some outside range' },
  { id: 'lipid-profile', name: 'Lipid profile', note: '5 results, all outside range' },
  { id: 'blood-count', name: 'Blood count', note: '8 results, all within range' },
]

export const CATEGORY_NAMES: Record<string, string> = {
  blood: 'Blood cells',
  sugar: 'Blood sugar',
  lipids: 'Cholesterol and fats',
  kidney: 'Kidneys',
  liver: 'Liver and proteins',
  electrolytes: 'Minerals and fluids',
  thyroid: 'Thyroid',
  vitamins: 'Vitamins and iron',
  inflammation: 'Inflammation',
}

const SAMPLE_PREFIX = 'sample-'
const OFFLINE = 'The analysis service is not responding. Try again in a minute, or open a sample report.'

export const isSample = (id: string) => id.startsWith(SAMPLE_PREFIX)

function urlFor(id: string) {
  return isSample(id) ? `/samples/${encodeURIComponent(id.slice(SAMPLE_PREFIX.length))}` : `/api/analyses/${encodeURIComponent(id)}`
}

export const jsonUrl = (id: string) => (isSample(id) ? `${urlFor(id)}.json` : urlFor(id))
export const pdfUrl = (id: string) => (isSample(id) ? `${urlFor(id)}-summary.pdf` : `${urlFor(id)}/report.pdf`)

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch {
    throw new Error(OFFLINE)
  }
  if (response.status === 204) return undefined as T
  const body = await response.json().catch(() => null)
  if (response.ok && body) return body as T
  if (typeof body?.detail === 'string') throw new Error(body.detail)
  throw new Error(response.status === 404 ? 'This analysis has expired or was deleted.' : OFFLINE)
}

export const loadAnalysis = (id: string) => request<Analysis>(jsonUrl(id))
export const deleteAnalysis = (id: string) => request<void>(jsonUrl(id), { method: 'DELETE' })

export function uploadReport(file: File) {
  const body = new FormData()
  body.append('file', file)
  return request<Analysis>('/api/analyses', { method: 'POST', body })
}

/** Why a file cannot be uploaded, or null when it can. */
export function fileProblem(file: { name: string; size: number }): string | null {
  if (!file.name.toLowerCase().endsWith('.pdf')) return 'Choose a PDF file. Photos and Word files are not supported.'
  if (file.size > 10 * 1024 * 1024) return 'This file is larger than 10 MB.'
  return null
}

export const formatValue = (n: number) => n.toLocaleString('en-US', { maximumFractionDigits: 4 })

export function rangeText(r: Pick<LabResult, 'range_min' | 'range_max'>): string {
  const { range_min: low, range_max: high } = r
  if (low !== null && high !== null) return `${formatValue(low)} to ${formatValue(high)}`
  if (high !== null) return `up to ${formatValue(high)}`
  if (low !== null) return `${formatValue(low)} or more`
  return 'no range given'
}

/** Where the normal band and the marker sit on the strip, as percentages of its width. */
export function strip(value: number, low: number | null, high: number | null) {
  if (low === null && high === null) return null
  const width = low !== null && high !== null ? high - low : (high ?? low ?? 1)
  const start = low === null ? 0 : Math.max(0, low - width * 0.7)
  const end = high === null ? (low ?? 0) + width : high + width * 0.7
  const place = (n: number) => ((n - start) / (end - start || 1)) * 100
  const marker = place(value)
  return {
    from: low === null ? 0 : place(low),
    to: high === null ? 100 : place(high),
    marker: Math.min(98, Math.max(2, marker)),
    offScale: marker > 100 || marker < 0,
  }
}
