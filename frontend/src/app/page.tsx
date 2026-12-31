import Link from 'next/link'
import { TryStrip } from '@/components/try-strip'
import { Upload } from '@/components/upload'
import { SAMPLES } from '@/lib/analysis'

export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="hero-words">
          <h1>Your lab report, in words you would use</h1>
          <p>Upload the PDF from your lab. Each result is placed on the range your lab printed and explained in a sentence or two.</p>
          <Upload />
        </div>
        <TryStrip />
      </section>

      <section className="samples">
        <h2>No report to hand? Open a sample</h2>
        <ul>
          {SAMPLES.map((s) => (
            <li key={s.id}>
              <Link href={`/results/sample-${s.id}`}>
                <strong>{s.name}</strong>
                <span>{s.note}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="facts">
        <div>
          <h2>What happens to your file</h2>
          <p>It is read in memory and never saved to disk. The results are forgotten within an hour, or as soon as you delete them.</p>
          <p>Your name and other details on the report are not kept. If the person running this site has turned on AI summaries, your test names and numbers are sent to OpenAI.</p>
        </div>
        <div>
          <h2>What it can read</h2>
          <p>Blood counts, blood sugar, cholesterol, kidney, liver, thyroid, minerals, vitamins and iron, from PDFs with selectable text.</p>
          <p>Scans and photos do not work yet. Tests it does not recognise are left out, so keep your original report.</p>
        </div>
        <div>
          <h2>How results are ordered</h2>
          <p>The further a result is from its range, the higher it appears. That order is a reading aid, not a measure of your health.</p>
        </div>
      </section>
    </>
  )
}
