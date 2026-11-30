"""End-to-end flow with the sample persona, using the offline demo model and real files."""

import functools
import http.server
import re
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo
from app.config import get_settings
from app.ingest import extract_text
from app.main import app
from app.render import TEMPLATES

client = TestClient(app)
PERSONA_FILES = sorted(demo.PERSONA_DIR.iterdir())
needs_tectonic = pytest.mark.skipif(get_settings().tectonic is None, reason="tectonic not installed")

SV_POSTING = (demo.JOBS_DIR / "kulturproducent-sv.txt").read_text(encoding="utf-8")
EN_POSTING = (demo.JOBS_DIR / "producer-en.txt").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setenv("CV_FAKE_LLM", "1")


@pytest.fixture
def jobs_server():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(demo.JOBS_DIR))
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def upload(paths=PERSONA_FILES):
    files = [("files", (p.name, p.read_bytes(), "application/octet-stream")) for p in paths]
    return client.post("/api/sources/upload", files=files).json()


def add_note():
    return client.post(
        "/api/sources/note",
        json={"name": "Anteckning", "text": demo.NOTE_FILE.read_text(encoding="utf-8")},
    ).json()


def analyse(posting=SV_POSTING) -> dict:
    response = client.post("/api/analyse", json={"job_text": posting})
    assert response.status_code == 200, response.text
    return response.json()


def compose(app_id: str) -> dict:
    response = client.post(f"/api/applications/{app_id}/compose")
    assert response.status_code == 200, response.text
    return response.json()


def draft(posting=SV_POSTING) -> dict:
    """Phase 1 with the suggested picks, then phase 2."""
    return compose(analyse(posting)["application"]["id"])


def pdf_text(cv, template="classic") -> str:
    response = client.post("/api/render", json={"cv": cv, "template": template})
    assert response.status_code == 200, response.text
    return " ".join(extract_text("cv.pdf", response.content).split())


def test_every_persona_format_can_be_uploaded():
    result = upload()
    assert result["errors"] == [] and len(result["added"]) == len(PERSONA_FILES) == 4
    texts = {s["name"]: client.get(f"/api/sources/{s['id']}").json()["text"] for s in client.get("/api/sources").json()}
    assert "2,4 Mkr" in texts["CV_Maja_Lindqvist.docx"] and "2011 – 2014 | Kandidatexamen" in texts["CV_Maja_Lindqvist.docx"]
    assert "9 800 åskådare" in " ".join(texts["Personligt_brev_Kulturhuset_Hamnen.pdf"].split())
    assert "## Styrkor" in texts["Om_mig.md"]
    assert "5 200 besökare" in " ".join(texts["Projekt_och_uppdrag.txt"].split())


def test_demo_seed_loads_files_and_note():
    assert demo.seed() == 5
    kinds = sorted(s["kind"] for s in client.get("/api/sources").json())
    assert kinds == ["file"] * 4 + ["note"]


def test_analysis_ingests_documents_then_splits_the_posting():
    upload()
    add_note()
    result = analyse()
    assert sorted(result["ingestion"]["ingested"]) == sorted([p.name for p in PERSONA_FILES] + ["Anteckning"])
    app_ = result["application"]
    assert app_["stage"] == "match" and app_["title"] == "Kulturproducent - Stadsmuseet i Nordhamn"

    kb = client.get("/api/kb").json()
    assert kb["pending"] == [] and kb["topics"]
    cards = {c["id"]: c for t in kb["topics"] for c in t["cards"]}
    assert all(c["sources"] for c in cards.values()), "every fact traces to a document"

    requests = app_["requests"]
    assert [r["kind"] for r in requests] == ["krav"] * 5 + ["merit"] * 2
    assert all(m["card"] in cards for r in requests for m in r["matches"])
    assert all(set(r["selected"]) <= {m["card"] for m in r["matches"]} for r in requests)
    assert any(r["selected"] for r in requests)

    # A second analysis only ingests what is new.
    assert analyse()["ingestion"]["ingested"] == []


def test_compose_uses_the_picks_and_stores_added_texts_for_the_next_ingestion():
    upload([demo.PERSONA_DIR / "Om_mig.md"])
    app_ = analyse()["application"]
    requests = app_["requests"]
    empty = next(r for r in requests if not r["selected"])
    empty["added"] = ["Ledde en VR-workshop för 30 deltagare på Kulturhuset Hamnen 2024."]
    picked = next(r for r in requests if r["selected"])
    picked["edits"] = {picked["selected"][0]: "Omformulerad fakta för just den här ansökan."}
    assert client.put(f"/api/applications/{app_['id']}/requests", json={"requests": requests}).status_code == 200

    composed = compose(app_["id"])
    assert composed["stage"] == "edit" and composed["cv"]["contact"]["name"] == "Maja Lindqvist"
    evidence = {r["text"]: r["evidence"] for r in composed["analysis"]["requirements"]}
    assert "VR-workshop" in evidence[empty["text"]]
    assert evidence[picked["text"]].startswith("Omformulerad fakta")

    added = [s for s in client.get("/api/sources").json() if s["name"].startswith("Tillägg:")]
    assert len(added) == 1
    text = client.get(f"/api/sources/{added[0]['id']}").json()["text"]
    assert "VR-workshop" in text and "Omformulerad fakta" in text and f"Krav: {empty['text']}" in text
    assert client.get("/api/kb").json()["pending"] == [added[0]["name"]]

    # The next analysis merges the additions into the knowledge base first.
    assert analyse()["ingestion"]["ingested"] == [added[0]["name"]]
    facts = [c["text"] for t in client.get("/api/kb").json()["topics"] for c in t["cards"]]
    assert any("VR-workshop" in f for f in facts)

    # Composing again updates the same additions document instead of adding another.
    compose(app_["id"])
    assert len([s for s in client.get("/api/sources").json() if s["name"].startswith("Tillägg:")]) == 1


def test_deleting_a_document_removes_its_facts():
    upload()
    analyse()
    om_mig = next(s for s in client.get("/api/sources").json() if s["name"] == "Om_mig.md")
    client.delete(f"/api/sources/{om_mig['id']}")
    kb = client.post("/api/kb/ingest").json()
    assert kb["ingestion"]["removed"] > 0
    assert all("Om_mig.md" not in c["sources"] for t in kb["topics"] for c in t["cards"])


def test_knowledge_base_facts_can_be_edited_deleted_and_rebuilt():
    upload([demo.PERSONA_DIR / "Om_mig.md"])
    kb = client.post("/api/kb/ingest").json()
    first = kb["topics"][0]["cards"][0]
    edited = client.put(f"/api/kb/cards/{first['id']}", json={"text": "Skarpare formulering."}).json()
    assert edited["topics"][0]["cards"][0]["text"] == "Skarpare formulering."
    assert edited["log"][0]["source"] == "You"
    count = sum(len(t["cards"]) for t in edited["topics"])
    after_delete = client.delete(f"/api/kb/cards/{first['id']}").json()
    assert sum(len(t["cards"]) for t in after_delete["topics"]) == count - 1
    assert client.put("/api/kb/cards/cffffff", json={"text": "x"}).status_code == 404
    rebuilt = client.post("/api/kb/rebuild").json()
    assert sum(len(t["cards"]) for t in rebuilt["topics"]) == count


def test_analysis_requires_sources():
    response = client.post("/api/analyse", json={"job_text": SV_POSTING})
    assert response.status_code == 502 and "at least one source" in response.json()["detail"]


def test_url_fetch_extracts_posting_and_drops_page_noise(jobs_server):
    text = client.post("/api/job/fetch", json={"url": f"{jobs_server}/kulturproducent.html"}).json()["text"]
    assert text.startswith("Kulturproducent till Stadsmuseet i Nordhamn") and "Meriterande" in text
    for noise in ("Lediga jobb", "cookies", "window.track", "Integritetspolicy"):
        assert noise not in text
    upload()
    assert draft(text)["title"] == "Kulturproducent - Stadsmuseet i Nordhamn"


def test_url_fetch_failures_ask_for_pasted_text(jobs_server):
    js_only = client.post("/api/job/fetch", json={"url": f"{jobs_server}/js-only.html"})
    assert js_only.status_code == 422 and "Paste the posting text" in js_only.json()["detail"]
    missing = client.post("/api/job/fetch", json={"url": f"{jobs_server}/finns-inte.html"})
    assert missing.status_code == 422 and "Paste the posting text" in missing.json()["detail"]


def test_edit_regenerate_and_reload():
    upload()
    app_ = draft()
    cv = app_["cv"]

    regenerated = client.post(
        f"/api/applications/{app_['id']}/regenerate", json={"cv": cv, "section": "summary", "instruction": "kortare"}
    ).json()
    assert regenerated["section"] == "summary" and len(regenerated["value"]) < len(cv["summary"])

    experience = client.post(
        f"/api/applications/{app_['id']}/regenerate", json={"cv": cv, "section": "experience", "instruction": ""}
    ).json()["value"]
    assert experience[0]["employer"] == "Kulturhuset Hamnen" and experience[0]["bullets"]

    cv["summary"] = regenerated["value"]
    cv["experience"][0]["bullets"][0]["text"] = "Egen formulering."
    cv["hidden_sections"] = ["volunteer"]
    saved = client.put(f"/api/applications/{app_['id']}", json={"cv": cv, "template": "fun", "title": "Min ansökan"}).json()
    reloaded = client.get(f"/api/applications/{app_['id']}").json()
    assert reloaded == saved
    assert reloaded["title"] == "Min ansökan" and reloaded["template"] == "fun"
    assert reloaded["cv"]["hidden_sections"] == ["volunteer"] and reloaded["cv"]["volunteer"]


@needs_tectonic
@pytest.mark.parametrize("template", list(TEMPLATES))
def test_pdf_reflects_edits_and_removed_sections(template):
    upload()
    cv = draft()["cv"]
    cv["experience"][0]["bullets"][0]["text"] = "Min egen formulering & mer."
    cv["hidden_sections"] = ["education", "languages", "references"]

    text = pdf_text(cv, template)
    upper = text.upper()
    assert "Maja Lindqvist" in text and "Min egen formulering & mer." in text
    assert all(h in upper for h in ("SAMMANFATTNING", "ERFARENHET", "UPPDRAG OCH PROJEKT"))
    assert not re.search(r"\b(UTBILDNING|SPRÅK|REFERENSER)\b", upper)
    assert "Göteborgs universitet" not in text, "removed section content is not printed"
    assert "Office 365" in text, "no typographic ligatures that would break keyword matching"
    assert not any(ch in text for ch in "\ufb00\ufb01\ufb02\ufb03\ufb04")


@needs_tectonic
@pytest.mark.parametrize("template, full_cv_pages", [("classic", 2), ("fun", 2), ("compact", 1)])
def test_page_count_is_reported_and_removing_a_section_can_fit_one_page(template, full_cv_pages):
    from io import BytesIO

    from pypdf import PdfReader

    upload()
    cv = draft()["cv"]

    def render(cv):
        response = client.post("/api/render", json={"cv": cv, "template": template})
        pages = len(PdfReader(BytesIO(response.content)).pages)
        assert response.headers["X-Page-Count"] == str(pages)
        return pages

    assert render(cv) == full_cv_pages
    cv["hidden_sections"] = ["volunteer", "digital_skills"]
    assert render(cv) == 1


@needs_tectonic
def test_english_posting_gives_english_cv():
    upload()
    cv = draft(EN_POSTING)["cv"]
    assert cv["language"] == "en" and cv["experience"][0]["role"] == "Producer"
    text = pdf_text(cv, "fun")
    upper = text.upper()
    assert all(h in upper for h in ("EXPERIENCE", "EDUCATION", "REFERENCES")) and "References available on request" in text
    assert "2020 – present" in text
