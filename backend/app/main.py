import asyncio
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models.medical import Analysis
from app.services import extractor, insights, scorer
from app.services.pdf_report import build_report
from app.store import Store
from app.upload_limit import UploadLimit

app = FastAPI(title="MedInsight AI", description="Reads lab-report PDFs and explains them in plain words.", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"])
app.add_middleware(UploadLimit, max_file_mb=settings.max_file_mb)

store = Store(settings.keep_minutes * 60, settings.max_stored)
reading = asyncio.Semaphore(settings.max_reading)


def analyse_text(text: str) -> Analysis:
    results = extractor.extract(text)
    if not results:
        raise HTTPException(422, "We could open this PDF but found no lab results we recognise in it.")
    score = scorer.score(results)
    insights.explain(results)
    return Analysis(
        id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat(timespec="seconds"),
        results=results,
        outside_count=sum(scorer.is_outside(r) for r in results),
        score=score,
        insights=insights.build(results, score),
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyses", status_code=201)
async def create_analysis(file: UploadFile = File(...)) -> Analysis:
    limit = settings.max_file_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"This file is larger than {settings.max_file_mb} MB.")
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(415, "This file is not a PDF.")
    try:
        async with reading:
            text = await run_in_threadpool(extractor.read_pdf, data, settings.max_pages)
    except extractor.UnreadablePDF as exc:
        raise HTTPException(422, "This PDF is damaged or password-protected, so we could not open it.") from exc
    except extractor.TooManyPages as exc:
        raise HTTPException(413, f"This PDF has more than {settings.max_pages} pages. Upload only the pages with lab results.") from exc
    except extractor.NoText as exc:
        raise HTTPException(422, "This PDF is a scan or photo with no readable text. Try the original from your lab.") from exc

    analysis = analyse_text(text)
    if settings.openai_api_key:
        await insights.add_ai_summary(analysis.insights, analysis.results, settings.openai_api_key, settings.openai_model)
    store.put(analysis)
    return analysis


def _load(analysis_id: str) -> Analysis:
    analysis = store.get(analysis_id)
    if not analysis:
        raise HTTPException(404, "This analysis has expired or was deleted.")
    return analysis


@app.get("/api/analyses/{analysis_id}")
def get_analysis(analysis_id: str) -> Analysis:
    return _load(analysis_id)


@app.get("/api/analyses/{analysis_id}/report.pdf")
def download_report(analysis_id: str) -> Response:
    pdf = build_report(_load(analysis_id))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="medinsight-summary.pdf"'})


@app.delete("/api/analyses/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: str) -> None:
    if not store.delete(analysis_id):
        raise HTTPException(404, "This analysis has expired or was deleted.")
