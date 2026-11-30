"""The two-phase flow: ingest pending sources, split the posting into requests and match cards (phase 1),
then compose the CV from what the applicant picked (phase 2). See docs/knowledge-base-flow.md."""

import uuid

from . import ingest, kb, llm, storage
from .models import CV, JobAnalysis, Request, Requirement

ADDED_TEXT_SOURCE = "Ditt tillägg"
BASIC_KINDS = ("profile", "education")


def run_ingestion(complete: llm.Complete | None = None) -> dict:
    """Merge every new or changed source into the knowledge base, one model call per source."""
    store = kb.load()
    removed = kb.drop_deleted_sources(store)
    pending = kb.pending_sources(store)
    changes = 0
    for source in pending:
        ops = llm.ingest_source(kb.cards_text(store), source["name"], source["text"], complete=complete)
        changes += len(kb.apply_operations(store, ops, source))
        kb.save(store)  # save after each source, so a later failure keeps earlier work
    if removed and not pending:
        kb.save(store)
    return {"ingested": [s["name"] for s in pending], "changes": changes, "removed": removed}


def _clean_requests(requests: list[Request], store: dict) -> list[dict]:
    """Give requests ids and drop card ids the model invented."""
    known = {c["id"] for c in store["cards"]}
    out = []
    for r in requests:
        r.id = r.id or uuid.uuid4().hex[:6]
        r.matches = [m for m in r.matches if m.card in known]
        matched = [m.card for m in r.matches]
        r.selected = [c for c in r.selected if c in known and c in matched]
        out.append(r.model_dump())
    return out


def analyse(job_text: str, job_url: str = "", complete: llm.Complete | None = None) -> dict:
    """Phase 1. Ingests first, so cards from the last application's additions are available."""
    if not ingest.list_sources():
        raise llm.LLMError("Add at least one source document or note before analysing a posting.")
    ingestion = run_ingestion(complete)
    store = kb.load()
    if not store["cards"]:
        raise llm.LLMError("The knowledge base is empty after ingestion. Check your sources in About me.")
    result = llm.analyse_posting(job_text, kb.cards_text(store), complete=complete)
    a = result.analysis
    title = " - ".join(p for p in (a.title, a.employer) if p) or "Untitled"
    application = storage.create_application(
        {
            "title": title,
            "job_text": job_text,
            "job_url": job_url,
            "template": "classic",
            "stage": "match",
            "posting": a.model_dump(),
            "requests": _clean_requests(result.requests, store),
            "analysis": JobAnalysis(title=a.title, employer=a.employer, language=a.language, keywords=a.keywords).model_dump(),
            "cv": CV(language=a.language).model_dump(),
        }
    )
    return {"application": application, "ingestion": ingestion}


def _card_line(store: dict, card_id: str, text: str) -> str:
    c = kb.card(store, card_id)
    t = kb.topic(store, c["topic"]) if c else None
    header = kb.topic_header(t) if t else ""
    sources = kb.source_names(store, c) if c else ""
    return f"   - [{header} | källor: {sources}] {text}"


def build_material(application: dict, store: dict) -> str:
    """The picks per request, then the basics from the knowledge base, as text for the compose prompt."""
    lines = ["REQUESTS AND WHAT THE APPLICANT PICKED"]
    for i, r in enumerate(application.get("requests", []), 1):
        lines.append(f"{i}. ({r.get('kind', 'krav')}) {r['text']}")
        picked = [cid for cid in r.get("selected", []) if kb.card(store, cid)]
        for cid in picked:
            text = r.get("edits", {}).get(cid) or kb.card(store, cid)["text"]
            lines.append(_card_line(store, cid, text))
        for text in r.get("added", []):
            if text.strip():
                lines.append(f"   - [{ADDED_TEXT_SOURCE}] {text.strip()}")
        if not picked and not any(t.strip() for t in r.get("added", [])):
            lines.append("   (nothing picked)")
    lines += ["", "BASICS FROM THE KNOWLEDGE BASE (contact details, education, languages, digital tools)"]
    for t in store["topics"]:
        if t["kind"] in BASIC_KINDS:
            lines.append(f"## {kb.topic_header(t)}")
            lines += [f"- {c['text']}" for c in store["cards"] if c["topic"] == t["id"]]
    return "\n".join(lines)


def save_additions(application: dict) -> None:
    """Store added and reworded texts as one source per application, so the next ingestion merges them."""
    store = kb.load()
    parts = []
    for r in application.get("requests", []):
        texts = [t.strip() for t in r.get("added", []) if t.strip()]
        for cid, text in r.get("edits", {}).items():
            original = kb.card(store, cid)
            if cid in r.get("selected", []) and text.strip() and (not original or text.strip() != original["text"]):
                texts.append(text.strip())
        if texts:
            parts.append(f"Krav: {r['text']}\n" + "\n".join(f"Text: {t}" for t in texts))
    if not parts:
        return
    body = "\n\n".join(parts)
    name = f"Tillägg: {application.get('title') or 'ansökan'}"
    source_id = application.get("additions_source")
    try:
        if source_id:
            ingest.update_source(source_id, name, body)
            return
    except KeyError:
        pass  # the user deleted it; create a new one
    source = ingest.add_source(name, "note", body)
    storage.update_application(application["id"], {"additions_source": source["id"]})


def compose(app_id: str, complete: llm.Complete | None = None) -> dict:
    """Phase 2: write the CV from the picks, then hand over to the editor."""
    application = storage.get_application(app_id)
    save_additions(application)
    application = storage.get_application(app_id)
    store = kb.load()
    cv = llm.compose_cv(application["job_text"], build_material(application, store), complete=complete)
    requirements = []
    for r in application.get("requests", []):
        picked = [r.get("edits", {}).get(c) or kb.card(store, c)["text"] for c in r.get("selected", []) if kb.card(store, c)]
        picked += [t for t in r.get("added", []) if t.strip()]
        requirements.append(Requirement(text=r["text"], evidence=" · ".join(picked), source="").model_dump())
    analysis = {**application.get("analysis", {}), "requirements": requirements}
    return storage.update_application(app_id, {"cv": cv.model_dump(), "analysis": analysis, "stage": "edit"})
