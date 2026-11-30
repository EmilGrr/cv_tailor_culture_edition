import json

import pytest

from app import llm
from app.llm import LLMError

VALID_CV = {
    "language": "sv",
    "summary": "Producent.",
    "experience": [{"role": "Producent", "employer": "Exempelmuseet", "bullets": [{"text": "Producerade 12 utställningar", "source": "cv.pdf"}]}],
}


def test_compose_cv_retries_when_cv_is_incomplete():
    replies = iter([json.dumps({"language": "sv", "summary": "Har femdubblat...", "experience": []}), json.dumps(VALID_CV)])
    calls = []

    def complete(system, user):
        calls.append(user)
        return next(replies)

    assert llm.compose_cv("job", "material", complete=complete).experience
    assert len(calls) == 2 and "no experience, projects or education" in calls[1]


def test_extract_json_ignores_surrounding_prose_and_fences():
    assert llm.extract_json('Here you go:\n```json\n{"a": 1}\n```') == {"a": 1}


def test_extract_json_without_object():
    with pytest.raises(ValueError):
        llm.extract_json("no json here")


def test_compose_cv_accepts_a_wrapped_cv_and_sends_job_and_material():
    seen = {}

    def complete(system, user):
        seen["system"], seen["user"] = system, user
        return json.dumps({"cv": VALID_CV})

    assert llm.compose_cv("THE JOB", "THE MATERIAL", complete=complete).summary == "Producent."
    assert "THE JOB" in seen["user"] and "THE MATERIAL" in seen["user"]
    assert "ONLY facts" in seen["system"] and "picked material" in seen["system"]


def test_compose_cv_retries_once_on_malformed_json():
    replies = iter(["not json", json.dumps(VALID_CV)])
    calls = []

    def complete(system, user):
        calls.append(user)
        return next(replies)

    assert llm.compose_cv("job", "material", complete=complete).summary == "Producent."
    assert len(calls) == 2 and "could not be parsed" in calls[1]


def test_compose_cv_fails_after_second_bad_response():
    with pytest.raises(LLMError, match="invalid JSON twice"):
        llm.compose_cv("job", "material", complete=lambda s, u: "still not json")


def test_analyse_posting_needs_requests():
    good = {"analysis": {"title": "Producent"}, "requests": [{"text": "Budgetansvar", "matches": [{"card": "c1"}]}]}
    replies = iter([json.dumps({"analysis": {}, "requests": []}), json.dumps(good)])
    result = llm.analyse_posting("job", "kb", complete=lambda s, u: next(replies))
    assert result.requests[0].text == "Budgetansvar" and result.requests[0].matches[0].strength == "direct"


def test_ingest_source_returns_operations():
    seen = {}

    def complete(system, user):
        seen["user"] = user
        return json.dumps({"operations": [{"op": "add_card", "topic": "t1", "text": "X"}, "junk"]})

    ops = llm.ingest_source("THE KB", "cv.pdf", "THE TEXT", complete=complete)
    assert ops == [{"op": "add_card", "topic": "t1", "text": "X"}]
    assert "THE KB" in seen["user"] and "DOCUMENT: cv.pdf" in seen["user"] and "THE TEXT" in seen["user"]


def test_regenerate_section_returns_validated_value(sample_cv):
    reply = json.dumps({"summary": "Kortare sammanfattning."})
    value = llm.regenerate_section("job", "corpus", sample_cv, "summary", "kortare", complete=lambda s, u: reply)
    assert value == "Kortare sammanfattning."


def test_regenerate_structured_section(sample_cv):
    reply = json.dumps({"experience": [{"role": "Producent", "bullets": [{"text": "X", "source": "cv.pdf"}]}]})
    value = llm.regenerate_section("job", "corpus", sample_cv, "experience", "", complete=lambda s, u: reply)
    assert value[0]["role"] == "Producent" and value[0]["bullets"][0]["text"] == "X"


def test_regenerate_unknown_section(sample_cv):
    with pytest.raises(LLMError, match="Unknown section"):
        llm.regenerate_section("job", "corpus", sample_cv, "contact", "", complete=lambda s, u: "")
