<div align="center">

# MedInsight AI

**Your lab report, in words you would use.**

Upload the PDF from your lab. Each result is placed on the range your lab printed and explained in a sentence or two.

[![CI](https://github.com/saipraveen-k/medinsight-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/saipraveen-k/medinsight-ai/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)

<img src="docs/demo.gif" alt="Uploading a metabolic panel and reading the explained results" width="860">

**[Open the live site](https://medinsight-ai.vercel.app)**

</div>

## What it does

- **Reads the report the way a person does.** Test, result, unit and range are read row by row, so a number in the range column is never mistaken for a result.
- **Uses your lab's own range.** Labs differ, so the printed range wins. A typical adult range is used only when none is printed, and it is labelled as such.
- **Shows its source.** Every explanation quotes the line of the report it came from.
- **Prepares you for the appointment.** You get questions to ask and a PDF summary to bring along.
- **Works without an AI key.** Explanations are written by hand for each test. An OpenAI summary is optional and off by default.

It recognises 49 tests across blood count, sugar, cholesterol, kidney, liver, electrolytes, thyroid, vitamins and inflammation.

## Run it

With Docker:

```bash
git clone https://github.com/saipraveen-k/medinsight-ai.git
cd medinsight-ai
docker compose up --build
```

Open http://localhost:3000. No report to hand? The home page has three samples.

<details>
<summary>Without Docker (Python 3.12 and Node 22)</summary>

```bash
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

</details>

## Host it

The live site runs the frontend on Vercel and the backend on Render's free plan.

| Part | Folder | Settings |
|---|---|---|
| Backend | `backend` | Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log`. Keep one worker, because results are held in memory. Access logs would record visitors' addresses next to their result links |
| Frontend | `frontend` | `BACKEND_URL` set to the backend's address. It is read at build time, so rebuild after changing it |

A free backend sleeps when nobody uses it. The page wakes it on load, but the first report after a quiet spell can take a minute.

## How it works

```mermaid
flowchart LR
    A[Lab PDF] --> B[Extractor<br/>rows to results]
    B --> C[Scorer<br/>distance from range]
    C --> D[Insights<br/>plain words, questions]
    D --> E[Web page]
    D --> F[PDF summary]
    G[(Catalogue<br/>names, ranges, wording)] --> B
    G --> C
    G --> D
```

| Part | File |
|---|---|
| Tests it knows, with their wording | [`catalog.py`](backend/app/services/catalog.py) |
| Reading rows, ranges and `<` / `>` results | [`extractor.py`](backend/app/services/extractor.py) |
| Ordering results | [`scorer.py`](backend/app/services/scorer.py) |
| Headline, questions, optional AI summary | [`insights.py`](backend/app/services/insights.py) |
| The range strip | [`range-strip.tsx`](frontend/src/components/range-strip.tsx) |

### How results are ordered

Each result outside its range gets points for how far outside it is, compared with the width of the range:

| Distance past the limit | Points |
|---|---|
| Up to a quarter of the range | 4 |
| Up to three quarters | 10 |
| Further | 20 |

Points are added up and capped at 100. A result that is low where low is harmless, such as ALT, adds nothing. A few tests, such as potassium and glucose, also have limits at which the page asks you to contact a doctor today.

**This is a reading aid, not a validated medical risk model.**

## Privacy

- PDFs are read in memory and never written to disk.
- Results are kept in memory for up to an hour, or until you delete them. A restart clears them sooner.
- Names, ages and filenames from the report are not kept.
- If you set `MEDINSIGHT_OPENAI_API_KEY`, test names and numbers are sent to OpenAI. Nothing else is.

There are no accounts: anyone with a result's link can open it until it expires. Use HTTPS if you host this.

## Known limits

- Scans and photos are not supported, because there is no text to read.
- PDFs can be up to 10 MB and 20 pages.
- Each result must be on one line with its name. Unusual layouts can be missed.
- Tests it does not recognise are left out, so keep the original report.
- Typical ranges are for adults and do not account for sex, age or pregnancy.

## API

| Method | Path | |
|---|---|---|
| `POST` | `/api/analyses` | Upload a PDF as `file`, get the analysis |
| `GET` | `/api/analyses/{id}` | Read it again |
| `GET` | `/api/analyses/{id}/report.pdf` | Download the summary |
| `DELETE` | `/api/analyses/{id}` | Forget it now |

Interactive docs are at `/docs` on the backend. Settings are in [`backend/.env.example`](backend/.env.example).

## Contributing

The easiest way to help is to add a test to [`catalog.py`](backend/app/services/catalog.py), or a row your lab prints that is not read correctly to [`test_extractor.py`](backend/tests/test_extractor.py). **Remove personal details first, and never commit a real report.**

```bash
cd backend && ruff check . && pytest
cd frontend && npm run typecheck && npm test
```

If you change extraction or wording, run `python -m scripts.build_samples` in `backend` to refresh the bundled samples.

## Team

Built by Team Bit Brothers: [saipraveen-k](https://github.com/saipraveen-k), [DhananiPavan](https://github.com/DhananiPavan) and [thumuganesh2028](https://github.com/thumuganesh2028). All rights reserved.

> MedInsight explains numbers. It does not diagnose and does not replace a clinician.
