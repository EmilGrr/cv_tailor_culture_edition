from fastapi.testclient import TestClient

from app import prompts
from app.checks import check_cv
from app.main import app
from app.models import CV
from app.render import _period

CORPUS = (
    "Tillsammans med en annan projektanställd inventerade vi ca 1 200 textila föremål på fyra månader. "
    "Hittade ca 40 föremål som saknade nummer. Praktik 10 veckor vt 2025."
)


def make_cv(summary="", bullets=(), **extra) -> CV:
    return CV.model_validate(
        {
            "summary": summary,
            "experience": [{"role": "Samlingsassistent", "bullets": [{"text": t} for t in bullets]}],
            **extra,
        }
    )


def test_clean_cv_has_no_warnings():
    cv = make_cv(
        "Inventerade tillsammans med en kollega ca 1 200 textila föremål.",
        ["Spårade de flesta av ca 40 föremål med saknat nummer via accessionsliggaren."],
    )
    assert check_cv(cv, CORPUS) == []


def test_number_missing_from_sources_is_flagged():
    cv = make_cv(bullets=["Inventerade 1 500 föremål på fyra månader i magasinet."])
    assert any("1500" in w and "does not appear" in w for w in check_cv(cv, CORPUS))


def test_thousands_separator_variants_match():
    cv = make_cv(bullets=["Inventerade ca 1200 föremål tillsammans med en kollega i magasinet."])
    assert check_cv(cv, CORPUS) == []


def test_summary_that_drops_an_approximation_is_flagged():
    cv = make_cv("Har inventerat 1 200 textila föremål i Primus.")
    assert any("approximate" in w for w in check_cv(cv, CORPUS))


def test_long_bullet_is_flagged():
    long = " ".join(["ord"] * 25)
    assert any("25 words" in w for w in check_cv(make_cv(bullets=[long]), CORPUS))


def test_repeated_fact_is_flagged():
    cv = make_cv(
        bullets=["Skrev en lathund för fotoflödet från kamera till Primus som nästa projektanställda använde."],
        projects=[{"title": "Lathund", "scope": "Skrev en lathund för fotoflödet från kamera till Primus för projektanställda."}],
    )
    assert any("Possible repeat" in w for w in check_cv(cv, CORPUS))


def test_check_endpoint_uses_sources():
    client = TestClient(app)
    client.post("/api/sources/note", json={"name": "Notes", "text": CORPUS})
    cv = make_cv(bullets=["Inventerade 999 föremål tillsammans med en kollega i magasinet."])
    warnings = client.post("/api/check", json={"cv": cv.model_dump()}).json()["warnings"]
    assert any("999" in w for w in warnings)


def test_same_start_and_end_prints_once():
    assert _period("vt 2025", "vt 2025", "idag") == "vt 2025"
    assert _period("2020", "2023", "idag") == "2020 – 2023"
    assert _period("2020", "", "idag") == "2020 – idag"


def test_section_prompt_shares_the_draft_rules():
    assert prompts.RULES in prompts.COMPOSE_PROMPT
    assert prompts.RULES in prompts.SECTION_SYSTEM_PROMPT
    # fake_llm routes section requests on this prefix.
    assert prompts.SECTION_SYSTEM_PROMPT.startswith("You rewrite ONE section")
