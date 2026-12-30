import { strip, type Status } from '@/lib/analysis'

/** A result drawn on its own normal range. The words beside it carry the same meaning for screen readers. */
export function RangeStrip({ value, low, high, status }: { value: number; low: number | null; high: number | null; status: Status }) {
  const shape = strip(value, low, high)
  if (!shape) return <div className="strip strip-empty" aria-hidden />
  return (
    <div className="strip" data-status={status} aria-hidden>
      <span className="strip-band" style={{ left: `${shape.from}%`, width: `${shape.to - shape.from}%` }} />
      <span className="strip-marker" data-off={shape.offScale || undefined} style={{ left: `${shape.marker}%` }} />
    </div>
  )
}
