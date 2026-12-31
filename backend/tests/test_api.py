import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError
from reportlab.pdfgen import canvas

from app import main
from app.config import Settings
from app.services import insights
from app.store import Store
from scripts.build_samples import OUT, sample

FIXTURES = Path(__file__).parent / "fixtures"
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(main.settings, "openai_api_key", "")


def upload(data, name="report.pdf"):
    return client.post("/api/analyses", files={"file": (name, data, "application/pdf")})


def test_full_journey():
    created = upload((FIXTURES / "metabolic-panel.pdf").read_bytes())
    assert created.status_code == 201
    body = created.json()
    assert (len(body["results"]), body["outside_count"], body["insights"]["source"]) == (11, 6, "rules")

    url = f"/api/analyses/{body['id']}"
    assert client.get(url).json() == body
    pdf = client.get(f"{url}/report.pdf")
    assert pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF-")
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_patient_details_are_not_returned():
    body = upload((FIXTURES / "metabolic-panel.pdf").read_bytes(), name="michael-brown.pdf").text.lower()
    assert "michael" not in body and "50 years" not in body


def test_nothing_is_written_to_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    upload((FIXTURES / "blood-count.pdf").read_bytes(), name="../../evil.pdf")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(("data", "status"), [(b"hello", 415), (b"%PDF-1.4 broken", 422), (b"%PDF-" + b"0" * (10 * 1024 * 1024), 413)])
def test_bad_files(data, status):
    response = upload(data)
    assert response.status_code == status and isinstance(response.json()["detail"], str)


def test_large_uploads_stay_in_memory(monkeypatch):
    def refuse(self):
        raise AssertionError("the upload was written to disk")

    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "rollover", refuse)
    assert upload(b"%PDF-1.4 broken" + b"0" * (9 * 1024 * 1024)).status_code == 422
    assert upload(b"%PDF-" + b"0" * (30 * 1024 * 1024)).status_code == 413


def test_oversized_upload_stops_early():
    sent = 0

    def endless():
        nonlocal sent
        yield b'--x\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n\r\n%PDF-'
        while sent < 40:
            sent += 1
            yield b"0" * (1024 * 1024)

    response = client.post("/api/analyses", content=endless(), headers={"content-type": "multipart/form-data; boundary=x"})
    assert response.status_code == 413 and response.json()["detail"] == "This file is larger than 10 MB."


def test_too_many_pages(monkeypatch):
    monkeypatch.setattr(main.settings, "max_pages", 2)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    for _ in range(3):
        pdf.drawString(72, 720, "Glucose 99 mg/dL 70 - 99")
        pdf.showPage()
    pdf.save()
    response = upload(buffer.getvalue())
    assert response.status_code == 413 and "more than 2 pages" in response.json()["detail"]


def fake_openai(monkeypatch, reply):
    sent = []

    class Client:
        def __init__(self, **_):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def create(self, **kwargs):
            sent.append(kwargs["messages"][1]["content"])
            if isinstance(reply, Exception):
                raise reply
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])

    monkeypatch.setattr(insights, "AsyncOpenAI", Client)
    monkeypatch.setattr(main.settings, "openai_api_key", "test")
    return sent


def test_ai_summary_sends_only_results(monkeypatch):
    sent = fake_openai(monkeypatch, "Plain words.")
    notes = upload((FIXTURES / "blood-count.pdf").read_bytes()).json()["insights"]
    assert (notes["source"], notes["summary"]) == ("ai", "Plain words.")
    assert "Hemoglobin: 13.5 g/dL" in sent[0] and "John" not in sent[0]


def test_ai_failure_keeps_builtin_summary(monkeypatch):
    fake_openai(monkeypatch, OpenAIError("down"))
    notes = upload((FIXTURES / "blood-count.pdf").read_bytes()).json()["insights"]
    assert notes["source"] == "rules" and notes["summary"].startswith("We compared 8 results")


def test_shared_openai_key_does_not_switch_ai_on(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "belongs-to-another-app")
    assert Settings(_env_file=None).openai_api_key == ""


def test_store_forgets():
    now = [0.0]
    store = Store(keep_seconds=60, limit=2, clock=lambda: now[0])
    analyses = [main.analyse_text("Glucose 90 mg/dL 70 - 100") for _ in range(3)]
    for a in analyses:
        store.put(a)
    assert store.get(analyses[0].id) is None and store.get(analyses[2].id)
    now[0] = 61
    assert store.get(analyses[2].id) is None


@pytest.mark.parametrize("name", ["blood-count", "metabolic-panel", "lipid-profile"])
def test_bundled_demo_matches_the_code(name):
    """If this fails, run: python -m scripts.build_samples"""
    assert json.loads((OUT / f"{name}.json").read_text(encoding="utf-8")) == sample(name)["json"]
