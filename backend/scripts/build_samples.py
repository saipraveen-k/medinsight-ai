"""Rebuilds the bundled demo results from the sample PDFs: python -m scripts.build_samples"""

import json
import shutil
from pathlib import Path

from app.main import analyse_text
from app.services.extractor import read_pdf
from app.services.pdf_report import build_report

FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures"
OUT = Path(__file__).parent.parent.parent / "frontend" / "public" / "samples"


def sample(name: str) -> dict:
    analysis = analyse_text(read_pdf((FIXTURES / f"{name}.pdf").read_bytes()))
    analysis.id, analysis.created_at = f"sample-{name}", "2026-02-12T00:00:00+00:00"
    return {"json": analysis.model_dump(mode="json"), "pdf": build_report(analysis)}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for path in sorted(FIXTURES.glob("*.pdf")):
        built = sample(path.stem)
        (OUT / f"{path.stem}.json").write_text(json.dumps(built["json"], indent=2) + "\n", encoding="utf-8", newline="\n")
        (OUT / f"{path.stem}-summary.pdf").write_bytes(built["pdf"])
        shutil.copy(path, OUT / path.name)
        print("built", path.stem)
