'use client'

import { useState } from 'react'
import { RangeStrip } from './range-strip'

const LOW = 3.5
const HIGH = 5.1

const WORDS = {
  low: 'Potassium keeps your heartbeat steady. Low levels can follow vomiting, diarrhea or water tablets.',
  normal: 'Potassium keeps your heartbeat steady. This result is within the range your lab printed.',
  high: 'Potassium keeps your heartbeat steady. High levels can come from kidney problems, medicines, or how the sample was handled.',
}

export function TryStrip() {
  const [value, setValue] = useState(5.4)
  const status = value < LOW ? 'low' : value > HIGH ? 'high' : 'normal'
  return (
    <figure className="slip">
      <p className="slip-line">
        <span>Potassium</span>
        <span>{value.toFixed(1)}</span>
        <span>mmol/L</span>
        <span>3.5 - 5.1</span>
      </p>
      <div className="slip-read">
        <p className="slip-status" data-status={status}>
          {status === 'normal' ? 'Within range' : status === 'high' ? 'A little high' : 'A little low'}
        </p>
        <div className="slip-strip">
          <RangeStrip value={value} low={LOW} high={HIGH} status={status} />
          <input
            type="range" min={2.4} max={6.2} step={0.1} value={value} aria-label="Potassium result, mmol/L"
            onChange={(e) => setValue(Number(e.target.value))}
          />
        </div>
        <p className="slip-words">{WORDS[status]}</p>
      </div>
      <figcaption>Drag the marker to see how a result is explained.</figcaption>
    </figure>
  )
}
