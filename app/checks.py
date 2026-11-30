"""Cheap, local checks on a CV draft. They catch the errors seen most in model drafts: numbers that are not in
the sources, qualifiers ("ca", "ungefär") dropped in the summary, overlong bullets and facts stated twice.
They only warn; the user decides."""

import re

from .models import CV

MAX_BULLET_WORDS = 22

# A number, allowing Swedish thousands separators ("1 200") and decimals ("2,4").
_NUMBER = re.compile(r"(?<![\w.,])\d{1,3}(?:[   ]\d{3})+(?![\d])|(?<![\w])\d+(?:[.,]\d+)?")
_QUALIFIERS = {"ca", "ca.", "cirka", "ungefär", "omkring", "drygt", "nästan", "över", "about", "around",
               "approximately", "roughly", "almost", "over", "c."}
_WORD = re.compile(r"[\wåäöÅÄÖéü]+", re.UNICODE)


def _norm_number(raw: str) -> str:
    return re.sub(r"[   ]", "", raw).replace(",", ".")


def _numbers(text: str) -> list[tuple[str, int]]:
    """(normalised number, start index) for every number in the text."""
    return [(_norm_number(m.group()), m.start()) for m in _NUMBER.finditer(text)]


def _qualified(text: str, index: int) -> bool:
    """True if one of the three words before `index` is a qualifier such as "ca"."""
    before = text[:index].lower().split()[-3:]
    return any(w.strip("(,;:") in _QUALIFIERS for w in before)


def _short(text: str, words: int = 8) -> str:
    parts = text.split()
    return " ".join(parts[:words]) + (" …" if len(parts) > words else "")


def _texts(cv: CV) -> list[tuple[str, str]]:
    """(where, text) for every free-text field a reader sees, except contact details and dates."""
    out = [("Summary", cv.summary)]
    out += [("Core skills", s) for s in cv.core_skills]
    for e in cv.experience:
        out += [(e.role or "Experience", b.text) for b in e.bullets]
    for p in cv.projects:
        out += [(p.title or "Projects", t) for t in (p.title, p.role, p.scope)]
    for ed in cv.education:
        out += [(ed.degree or "Education", t) for t in (ed.degree, ed.details)]
    for v in cv.volunteer:
        out += [(v.organisation or "Volunteering", t) for t in (v.role, v.details)]
    out += [("Digital skills", s) for s in cv.digital_skills]
    return [(where, text) for where, text in out if text and text.strip()]


def _content_words(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text) if len(w) > 3}


def check_cv(cv: CV, corpus: str) -> list[str]:
    warnings: list[str] = []
    texts = _texts(cv)

    # 1. Numbers must come from the sources.
    corpus_numbers = {n for n, _ in _numbers(corpus)}
    seen: set[tuple[str, str]] = set()
    for where, text in texts:
        for number, _ in _numbers(text):
            if number not in corpus_numbers and (where, number) not in seen:
                seen.add((where, number))
                warnings.append(f"{where}: the number {number} does not appear in your sources. Check it.")

    # 2. A number that is always approximate in the sources must stay approximate in the summary.
    for number, index in _numbers(cv.summary):
        in_corpus = [i for n, i in _numbers(corpus) if n == number]
        if in_corpus and all(_qualified(corpus, i) for i in in_corpus) and not _qualified(cv.summary, index):
            warnings.append(f"Summary: {number} is approximate in your sources (\"ca\", \"ungefär\"). Keep that word.")

    # 3. Overlong bullets.
    for e in cv.experience:
        for b in e.bullets:
            n = len(b.text.split())
            if n > MAX_BULLET_WORDS:
                warnings.append(f"{e.role or 'Experience'}: a bullet has {n} words (max {MAX_BULLET_WORDS}): “{_short(b.text)}”")

    # 4. The same fact stated twice (outside the summary, which may restate in short form).
    units = [(w, t) for w, t in texts if w not in ("Summary", "Core skills", "Digital skills") and len(t.split()) >= 6]
    for i, (where_a, a) in enumerate(units):
        words_a = _content_words(a)
        for where_b, b in units[i + 1 :]:
            words_b = _content_words(b)
            if len(words_a) >= 4 and len(words_b) >= 4:
                overlap = len(words_a & words_b) / min(len(words_a), len(words_b))
                if overlap >= 0.7:
                    warnings.append(f"Possible repeat: “{_short(a)}” ({where_a}) and “{_short(b)}” ({where_b}).")
    return warnings
