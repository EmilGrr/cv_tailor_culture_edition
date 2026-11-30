"""The knowledge base: fact cards grouped by topic, derived from the applicant's sources.

Sources (uploads and notes) stay the ground truth. Every new or changed source is merged into the knowledge base
by an LLM that returns operations; this module applies them, so the model can never rewrite the whole store.
Deleted sources are removed from the cards that cite them, and cards left without a source are dropped."""

import hashlib
import json
import uuid
from datetime import datetime, timezone

from . import ingest
from .config import get_settings

TOPIC_KINDS = ("profile", "role", "education", "project", "organisation", "skill", "other")
LOG_LIMIT = 200


def _path():
    return get_settings().data_dir / "kb.json"


def _empty() -> dict:
    return {"topics": [], "cards": [], "ingested": {}, "log": []}


def load() -> dict:
    path = _path()
    if not path.exists():
        return _empty()
    return {**_empty(), **json.loads(path.read_text(encoding="utf-8"))}


def save(kb: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    kb["log"] = kb["log"][:LOG_LIMIT]
    path.write_text(json.dumps(kb, ensure_ascii=False, indent=2), encoding="utf-8")


def _new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:7]


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def topic(kb: dict, topic_id: str) -> dict | None:
    return next((t for t in kb["topics"] if t["id"] == topic_id), None)


def card(kb: dict, card_id: str) -> dict | None:
    return next((c for c in kb["cards"] if c["id"] == card_id), None)


def topic_header(t: dict) -> str:
    """"Projektanställd samlingsassistent, Upplandsmuseet, sep–dec 2025" for prompts and the UI."""
    title, organisation = t.get("title", ""), t.get("organisation", "")
    if organisation.strip().lower() == title.strip().lower():
        organisation = ""
    return ", ".join(p for p in (title, organisation, t.get("period")) if p)


# ---------- Pending work ----------

def pending_sources(kb: dict | None = None) -> list[dict]:
    """Sources that are new or changed since they were last ingested."""
    kb = kb or load()
    return [s for s in ingest.list_sources() if kb["ingested"].get(s["id"]) != _hash(s["text"])]


def drop_deleted_sources(kb: dict) -> int:
    """Forget sources that no longer exist. Returns how many cards were removed."""
    existing = {s["id"] for s in ingest.list_sources()}
    gone = set(kb["ingested"]) - existing
    if not gone:
        return 0
    for source_id in gone:
        del kb["ingested"][source_id]
    before = len(kb["cards"])
    for c in kb["cards"]:
        c["sources"] = [s for s in c["sources"] if s not in gone]
    kb["cards"] = [c for c in kb["cards"] if c["sources"]]
    _drop_empty_topics(kb)
    removed = before - len(kb["cards"])
    if removed:
        kb["log"].insert(0, {"at": _now(), "source": "", "changes": [f"Removed {removed} card(s) whose documents were deleted."]})
    return removed


def _drop_empty_topics(kb: dict) -> None:
    used = {c["topic"] for c in kb["cards"]}
    kb["topics"] = [t for t in kb["topics"] if t["id"] in used]


# ---------- Applying model operations ----------

def apply_operations(kb: dict, operations: list[dict], source: dict) -> list[str]:
    """Apply ingestion operations from the model for one source. Invalid operations are skipped and logged."""
    sid = source["id"]
    new_topics: dict[str, str] = {}  # the model's temporary keys -> real ids
    changes: list[str] = []

    def resolve_topic(ref: str) -> dict | None:
        return topic(kb, new_topics.get(ref, ref))

    def cite(c: dict) -> None:
        if sid not in c["sources"]:
            c["sources"].append(sid)
        c["updated"] = _now()

    for op in operations:
        kind = op.get("op")
        text = " ".join(str(op.get("text", "")).split())
        if kind == "add_topic":
            t = {
                "id": _new_id("t"),
                "title": str(op.get("title", "")).strip() or "Övrigt",
                "kind": op.get("kind") if op.get("kind") in TOPIC_KINDS else "other",
                "organisation": str(op.get("organisation", "")).strip(),
                "period": str(op.get("period", "")).strip(),
            }
            kb["topics"].append(t)
            new_topics[str(op.get("key", t["id"]))] = t["id"]
            changes.append(f"New topic: {topic_header(t)}")
        elif kind == "update_topic" and (t := resolve_topic(str(op.get("topic", "")))):
            for field in ("title", "organisation", "period"):
                if str(op.get(field, "")).strip():
                    t[field] = str(op[field]).strip()
            changes.append(f"Updated topic: {topic_header(t)}")
        elif kind == "add_card" and text and (t := resolve_topic(str(op.get("topic", "")))):
            kb["cards"].append({"id": _new_id("c"), "topic": t["id"], "text": text, "sources": [sid], "updated": _now()})
            changes.append(f"Added: {text}")
        elif kind == "update_card" and text and (c := card(kb, str(op.get("card", "")))):
            if c["text"] != text:
                changes.append(f"Reworded: {c['text']} → {text}")
            c["text"] = text
            cite(c)
        elif kind == "confirm_card" and (c := card(kb, str(op.get("card", "")))):
            cite(c)
        elif kind == "merge_cards" and text:
            ids = [i for i in op.get("cards", []) if card(kb, i)]
            if len(ids) < 2:
                changes.append(f"Skipped a merge with fewer than two known cards: {text}")
                continue
            keep, rest = card(kb, ids[0]), [card(kb, i) for i in ids[1:]]
            for other in rest:
                keep["sources"] += [s for s in other["sources"] if s not in keep["sources"]]
                kb["cards"].remove(other)
            keep["text"] = text
            cite(keep)
            changes.append(f"Merged {len(ids)} cards: {text}")
        elif kind == "remove_card" and (c := card(kb, str(op.get("card", "")))):
            # Only a source's own facts can be withdrawn by that source.
            if c["sources"] == [sid]:
                kb["cards"].remove(c)
                changes.append(f"Removed: {c['text']}")
            elif sid in c["sources"]:
                c["sources"].remove(sid)
        else:
            changes.append(f"Skipped an operation the knowledge base could not apply: {kind}")
    _drop_empty_topics(kb)
    kb["ingested"][sid] = _hash(source["text"])
    kb["log"].insert(0, {"at": _now(), "source": source["name"], "changes": changes or ["No new facts."]})
    return changes


# ---------- Text for prompts ----------

def cards_text(kb: dict) -> str:
    """The whole knowledge base, one topic header and its cards with ids."""
    lines = []
    for t in kb["topics"]:
        lines.append(f"## [{t['id']}] ({t['kind']}) {topic_header(t)}")
        lines += [f"- [{c['id']}] {c['text']}" for c in kb["cards"] if c["topic"] == t["id"]]
    return "\n".join(lines) or "(empty)"


def source_names(kb: dict, c: dict) -> str:
    names = {s["id"]: s["name"] for s in ingest.list_sources()}
    return ", ".join(names.get(s, "?") for s in c["sources"])


# ---------- User edits in About me ----------

def edit_card(card_id: str, text: str) -> dict:
    kb = load()
    c = card(kb, card_id)
    if not c:
        raise KeyError(card_id)
    c["text"] = " ".join(text.split())
    c["updated"] = _now()
    kb["log"].insert(0, {"at": _now(), "source": "You", "changes": [f"Edited: {c['text']}"]})
    save(kb)
    return c


def delete_card(card_id: str) -> None:
    kb = load()
    c = card(kb, card_id)
    if not c:
        raise KeyError(card_id)
    kb["cards"].remove(c)
    _drop_empty_topics(kb)
    kb["log"].insert(0, {"at": _now(), "source": "You", "changes": [f"Deleted: {c['text']}"]})
    save(kb)


def reset() -> None:
    """Forget the derived knowledge base; the next ingestion rebuilds it from every source."""
    save(_empty())
