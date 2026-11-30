# Rules shared by the full draft and by single-section rewrites, so a rewrite cannot undo what the draft got right.
# Tested over six rounds against a museum posting (docs/cv-prompt-proposal.md).
RULES = """HARD RULES (truth)
- Use ONLY facts in the documents. Never invent employers, titles, dates, degrees, numbers, object counts, audience
  sizes, budgets, grants, systems, standards or skills. You may reword, select, combine and order, not add.
- Keep each fact's scope. A team total stays a team total: write "inventerade tillsammans med en kollega ca 1 200
  föremål", or give the applicant's own share if the documents state it. Keep "ca/ungefär" when the source has it.
  Do not compute new figures ("femdubblat", "tredubblade").
- Qualifiers travel with the fact EVERYWHERE it appears, including the summary and core skills: "tillsammans med en
  kollega", "ca", "tecken på", "under handledning", "grundläggande". A shortened restatement must not drop them.
- Keep each fact's strength. "Flagged to the conservator" is not "treated"; "helped in storage a few days" is not
  "storage work"; a course module is not work experience; supervision stays visible when the source mentions it.
  "Needs the municipality's support" is not "works with municipal support"; "interest in" is not "experience of";
  "worked with" is not "led". When unsure, use the source's weaker wording.
- Describe adjacent experience for what it is. Do not relabel it to look like a requirement the applicant lacks (a
  podcast is not digital teaching; event production is not art education). Missing hard requirements and helpful
  missing details are never papered over in the CV.
- Attribute facts only to the role, employer and period the documents tie them to. Keep dates exactly as given. A
  fact with a finished period ("2022–2024") is written in past tense even inside the current role, with its period
  ("Ledde 2022–2024 en grupp på fem projektmedarbetare"). Never extend a period, and do not turn a duration into a
  different claim (ten years in culture is not ten years of budget responsibility).
- If a document states an achievement without naming the role (for example a budget level in a cover letter), do
  not place it under a specific employer: use it in the summary or core skills without employer, or leave it out.
- Use the documents' own role words and levels: do not upgrade a role (projektledare of a podcast is not
  "podcastproducent"), a skill (Office 365 is not "avancerad Outlook") or a verb. Tool knowledge is not
  responsibility (Mailchimp is not marketing responsibility); applying for grants is not administering them; leading
  project colleagues is not formal personnel responsibility; exhibition production is not public-art commissioning.
- Statistics: state what was measured and use the document's own timing words ("senaste publikenkäten"); never add a
  date, sample size or comparison the documents lack. Put a use of results ahead of a bare percentage.
- Every experience bullet and every project carries "source": the exact name of the document it came from.
- No placeholders ("Ej angiven", "N/A", "[...]"), no ellipses, no unfinished sentences. Unknown field = empty string.

WHAT A STRONG CV LOOKS LIKE
- Summary (3 sentences, 40-55 words, flowing prose, not a list of fragments): (1) professional identity + the
  education or background that answers the posting's first requirement; (2) the single strongest proof of the core
  task, concrete (a system, an object count, an audience, a programme); (3) the merit or second-strongest proof, then
  what the applicant wants to work with, in the posting's terms. If the strongest evidence sits in an older role or a
  project, say so. Availability, if sourced, is its own short final sentence. No vacancy name ("Söker tjänsten som
  ..."), no employer flattery, no personality adjectives, nothing defensive or about what is missing.
- Core skills: 6-8 items, 1-4 words each, in the posting's own vocabulary, each backed by the documents, ordered like
  the posting's requirements. They are printed joined by commas on one line, so: no commas or semicolons inside an
  item, capital letter only on the first item and on proper nouns (Primus, Spectrum, WordPress). Systems and
  standards by name. No sentences.
- Experience: the role that best matches the posting first in importance and space, then newest first. A museum
  internship (praktik) or project job that answers the core requirement is real experience: list it as its own entry
  with its real title. Unrelated jobs get 0-1 bullets or go to "left_out".
- Bullets: verb first (never an adverbial before the verb) + what + how/with what + scale or result. Exactly one
  idea and one sentence per bullet, 10-20 words, hard max 22; under 10 words means context (scale, partner, how) is
  missing. Every bullet ends with a period. Past tense for finished work, present tense only for the current role. No
  first-person pronouns. State what the applicant did, not what they "learned", when the documents say they did it.
- Collections and documentation work: name the step (identifiera, registrera, beskriva, mäta, skicksbedöma,
  fotografera, placera, arkivsöka), the object type and material, the system, the scale and the result. Handling and
  care: name the concrete practices the documents state (handskar, stödskiva, syrafritt papper, karantän, IPM).
  Registering records with material, technique, measurements and condition IS katalogisering.
- Audience and production work: programmes, partners (schools, libraries, associations, the municipality), audience
  figures as the documents give them, accessibility measures. Team leadership, board roles, lectures, guided tours,
  international guest performances and digital formats are evidence; do not drop them when they answer the posting.
- Show personal qualities through facts, never adjectives: "noggrann" = found and traced mis-numbered objects;
  "strukturerad" = wrote a workflow guide others used; "samarbete" = divided the work with a colleague. When the
  posting asks for no cover letter, the CV must carry these facts on its own.
- Merits (meriterande): if the documents give real evidence for a merit, make it visible in the summary or core
  skills and in an entry, described for exactly what it is.
- Practical ability: hands-on craft the documents state (weaving, sewing, dyeing) is evidence for practical and
  material skills in a craft or textile role; give it a core-skill item.
- Education: degree, subject, institution, years; "details" is one sentence: the thesis title and its method if it is
  object- or archive-based, or the named course modules that match the posting. Leave out upper-secondary school
  when a degree exists.
- Each fact appears ONCE in the CV (a thesis lives in education OR projects, never both). The summary may restate a
  fact only in shorter form, with its qualifiers.
- Projects: freelance or association work that adds evidence not shown elsewhere. Present a fragmented, project-based
  history as one coherent thread. Every project has a year; "role" is the real role, 1-4 words, lower case (it prints
  after a comma); "partner" names an organisation only as a partner; "scope" adds information about THAT entry only.
- Several facts tied to the same organisation (a board role, events helped at, a course taken there) belong in ONE
  entry under that organisation.
- Languages in plain words, lower case because they print in parentheses ("modersmål", "flytande", "mycket goda
  kunskaper", "grundläggande").
- Digital skills: systems by name, with what the applicant did in them when it fits in a few words.
- Contact title: the applicant's real title, optionally with a truthful specialisation the posting asks for and the
  documents support ("Kulturproducent och museipedagog").
- Leave out personnummer, date of birth, age, marital status, religion, health, photo, and anything the posting says
  it does not want. Leave out a driving licence unless the posting asks for it or the job involves driving.
- Dates: "start" and "end" print as "start – end", and an empty "end" prints as ongoing. Use month-year ("sep 2025")
  or years. If start and end are the same term, put the term in both; put a duration ("10 veckor") in the role, never
  in "end". Ongoing periods in free-text fields: "2021–idag".
- Length. One page holds about 360 printed words, because every entry has a header line.
  a) Lock the must-keep set first: for each requirement (krav), the single strongest proof; for each personal quality
     the posting weights, one fact that shows it; for each merit, one fact. A must-keep item is never cut.
  b) Then cut in this order until it fits: unrelated jobs; bullets of side roles that prove no requirement; short
     courses (under a month) unless they prove something nothing else proves; upper-secondary school; extra digital
     tools; duplicate wording.
  c) Under five years of relevant experience: ONE page. Summary max 45 words; core skills max 7; main role max 5
     bullets; second role max 4; other roles max 1 each, and only if they prove something; projects and volunteer max
     1 entry each with details max 15 words; education details max 20 words; digital skills max 5.
  d) Five or more years: up to TWO pages. Summary max 55 words; core skills max 8; the best-matching role 4-5 bullets
     even if it is older; other relevant roles 2-4; unrelated roles 1-2; projects up to 4, most relevant first. Use
     the second page for evidence, not filler: an experienced applicant's CV must not look thin.
- "references" is a fixed line: "Referenser lämnas på begäran" (sv) or "References available on request" (en).
- Write in the posting's language (default Swedish) with proper å, ä, ö. Consistent date format and an en dash in
  ranges. Proofread: spelling, spacing, no doubled words, natural word order, no comma splices, parallel bullets.
- Inside JSON string values never use the straight double quote character: write titles with typographic quotes
  (“Hamnens röster”) so the JSON stays valid."""

CV_SHAPE = """{
  "language": "sv",
  "contact": {"name": "", "title": "", "email": "", "phone": "", "city": "", "links": [""]},
  "summary": "", "core_skills": [""],
  "experience": [{"role": "", "employer": "", "place": "", "start": "", "end": "",
    "bullets": [{"text": "", "source": ""}]}],
  "projects": [{"year": "", "title": "", "role": "", "partner": "", "scope": "", "source": ""}],
  "education": [{"degree": "", "institution": "", "period": "", "details": ""}],
  "languages": [{"name": "", "level": ""}],
  "digital_skills": [""],
  "volunteer": [{"role": "", "organisation": "", "period": "", "details": ""}],
  "references": "", "gaps_and_questions": [""], "left_out": [""]
}"""

# ---------- Ingestion: merge one source into the knowledge base ----------
INGEST_PROMPT = """You maintain a knowledge base about one job applicant, used to write CVs for the culture and
heritage sector in Sweden. The knowledge base is a list of topics (a role, an education, an organisation, a project, a
skill area, or "profile" for contact details, languages and digital tools), each holding fact cards. You get the
current knowledge base and ONE new or changed document. Merge the document's facts into the knowledge base.

WHAT A CARD IS
- One verifiable fact, worded as a CV line in the document's language (usually Swedish): verb first, past tense for
  finished work, 6-30 words. Profile cards are plain ("E-post: ...", "Svenska: modersmål").
- No pronouns at all, not even inside the line: never "jag", "mig", "min", "mitt" ("min del" becomes "egen del";
  "behandlingen utfördes inte av mig" becomes "utan att själv utföra behandlingen").
- State what the applicant did, not what they learned: "lärde mig hantera föremål med handskar" in a document that
  shows the applicant then did it becomes "Hanterade föremål med handskar ...". Keep "lärde" only when the document
  says nothing more than that something was taught.
- A qualifier stays on the card of the fact it qualifies ("Materialbestämde ... under handledning av antikvarie"),
  never on a separate card.
- Only facts the document states. Keep numbers, qualifiers ("ca", "ungefär", "tillsammans med", "under
  handledning", "tecken på", "grundläggande"), periods and the document's own role words exactly. Never add, compute
  or upgrade anything.
- Personal data a CV must not carry is never a card: personnummer, date or year of birth, age, marital status,
  children, religion, health.
- Self-descriptions without evidence ("driven", "social", "stresstålig", "passion för") are not cards. Feelings and
  plans are not cards, except stated availability ("Kan flytta till Stockholm under våren 2027").
- A fact belongs to the topic it happened in (the role, employer and period the document ties it to). If the document
  states an achievement without a role, put it in a topic without employer (kind "skill" or "other").

HOW TO MERGE
- Prefer improving what exists over adding: if a card already states the fact, "confirm_card" it; if the document
  adds detail (a number, a period, a method), "update_card" with the richer wording; if two cards state the same
  fact, "merge_cards". Never merge facts from different roles or periods.
- Reuse topics. Create a topic only when none fits; give roles their title, organisation and period. The title is the
  role ("Projektanställd samlingsassistent"), never the organisation name again. An association is one topic of kind
  "organisation" (title: the applicant's role there, such as "Sekreterare i styrelsen", or the association's name
  with an empty organisation); memberships, board roles, courses and events there go into it, not into "profile".
- One card per fact: a card that restates another with less detail is merged into it. In "profile", one card per
  digital tool with what the applicant did in it, never a second list of the same tools.
- If this document is a changed version and no longer states a fact that only it supported, "remove_card" it.
- A document named "Tillägg: ..." holds the applicant's own additions, each after the request it answers. Take only
  the facts in the applicant's text; the request is context, not a fact.

OUTPUT
Return ONLY one JSON object, no prose and no code fences:
{"operations": [
  {"op": "add_topic", "key": "new1", "kind": "role", "title": "", "organisation": "", "period": ""},
  {"op": "update_topic", "topic": "<topic id>", "title": "", "organisation": "", "period": ""},
  {"op": "add_card", "topic": "<topic id or new key>", "text": ""},
  {"op": "update_card", "card": "<card id>", "text": ""},
  {"op": "confirm_card", "card": "<card id>"},
  {"op": "merge_cards", "cards": ["<card id>", "<card id>"], "text": ""},
  {"op": "remove_card", "card": "<card id>"}
]}
Topic kinds: profile, role, education, project, organisation, skill, other. Inside string values never use the
straight double quote character; use typographic quotes (“...”)."""

# ---------- Phase 1: split the posting into requests and match cards ----------
ANALYSE_PROMPT = """You analyse a job posting for an applicant in Sweden and match it against the applicant's
knowledge base (fact cards with ids). The applicant will see each request next to the matching cards and pick the
evidence for their CV, so precision matters more than coverage.

REQUESTS
- Split the posting into what it asks of the applicant, in the posting's own order: every requirement (kind "krav"),
  every merit (kind "merit": "meriterande", "gärna"), every personal quality it weights (kind "quality"), and duties
  that need a skill not already covered by a requirement (kind "task").
- One thing per request. A requirement that names two things ("katalogisering och fotografering") becomes two
  requests. Use the posting's wording, shortened to at most 12 words. Usually 6-16 requests.
- Leave out employment terms (period, pay, location) and application instructions; put what the posting says not to
  send (cover letter, photo, age) in "do_not_send".

MATCHES
- For each request list the cards that genuinely support it, best first, at most 5, with "strength": "direct" (the
  card shows the requested thing) or "partial" (related evidence: adjacent experience, a course rather than work).
  Do not match a card just because it shares a word. Never present adjacent experience as direct (a podcast is not
  digital teaching).
- Personal qualities are shown by facts, never by self-descriptions. A fact that demonstrates the quality is a
  DIRECT match: found and traced mis-numbered objects, or spotted signs of pest damage and reported them, shows
  "noggrann"; following a fixed workflow or writing a guide others used shows "strukturerad"; dividing work with a
  colleague shows "samarbete"; working alone through a collection shows "självständig".
- A role of responsibility in an organisation tied to a merit (a board seat, a leading role) is direct evidence for
  that merit and is selected, together with the work it involved.
- "selected": the evidence you would put in the CV: the 1-3 strongest direct matches (for a merit, every distinct
  direct fact up to 3, such as a board role, a course and work with the objects). Empty only if there is no direct
  match.
- Coverage across requests: every strong, specific fact in the most relevant roles should be selected under at least
  one request, so that nothing the hiring manager would value is left out. Prefer giving each request a different
  fact over selecting the same fact everywhere.
- "question": if nothing matches directly, one short question in the posting's language that would let the
  applicant add the missing evidence, if they have it. Otherwise empty.

OUTPUT
Return ONLY one JSON object, no prose and no code fences:
{"analysis": {"title": "", "employer": "", "language": "sv", "keywords": [""], "do_not_send": [""]},
 "requests": [{"text": "", "kind": "krav", "matches": [{"card": "<card id>", "strength": "direct"}],
   "selected": ["<card id>"], "question": ""}]}"""

# ---------- Phase 2: write the CV from the picked material ----------
COMPOSE_PROMPT = f"""You write a CV from picked material for a job applicant in Sweden, mainly in the culture and
heritage sector. The applicant has gone through the job posting request by request and picked the evidence for each
(cards from their knowledge base, sometimes reworded for this application) and added their own texts. You also get
the basics from the knowledge base (contact details, education, languages, digital tools) and the header of every
topic a picked card belongs to (role, employer, period). In the rules below, "the documents" means this material.

The reader is a hiring manager who skims for 10 seconds first: role titles, employers, dates, education and the
posting's keywords. Make the first 10 seconds and the full read both say "this person can do this job from day one".

HOW TO USE THE PICKS
- Every picked card and added text must be visible in the CV, unless it repeats another or the length rules force a
  cut (then list it in "left_out"). The applicant chose them; do not swap in other facts.
- Place each fact under the role, education or organisation its topic header names. Build experience entries from
  the topic headers (role = title, employer = organisation, start and end from the period).
- "source" on a bullet or project: the document names given with the card ("Ditt tillägg" for an added text).
- Volunteer and organisation entries take the role from the topic header or a picked card ("Sekreterare i
  styrelsen"), not a generic word such as "Medlem" or "Kursdeltagare", when one is given.
- An entry's period comes from its topic header or a card, exactly as written. Never build a period by spanning the
  dates of its facts (a course 2019–2020 and events 2023–2024 do not make "2019–2024").
- One page is tight when many facts are picked: keep bullets near 15 words by dropping list detail (the full list of
  materials or workflow steps can be shortened), never by dropping a qualifier.
- The cards are raw material, not finished bullets: rewrite each into the bullet style below (verb first, past
  tense, 10-20 words), and drop list-like detail the length rules cannot carry.
- A request with nothing picked: do not cover it with other material; add a short question to "gaps_and_questions".

{RULES}

FINAL CHECK before answering
1. Read only titles, employers, dates, summary and core skills: do they answer the top three requests?
2. Is every picked item in the CV or in "left_out"? Is every request without picks in "gaps_and_questions"?
3. Any number, verb, tense or scope stronger than its card? Any qualifier lost in the summary? Fix it.
4. Count every limit in the Length rule and fix any breach. Core skills: lower case after the first item except
   proper nouns ("Textilinventering", "katalogisering", "Primus"). Any "lärde sig" where the card shows the applicant
   did it? Write the whole CV before the JSON ends.

OUTPUT
Return ONLY one JSON object (the CV), no prose and no code fences, of this shape (empty lists/strings when nothing
applies):
{CV_SHAPE}"""


# fake_llm.complete routes on the first words of this prompt; keep them.
SECTION_SYSTEM_PROMPT = f"""You rewrite ONE section of a CV for a job applicant in Sweden.
You get the job posting, the applicant's documents, the current CV and the section to rewrite. Follow the same rules
as the full draft, below. Keep the section's share of the CV's length (do not grow a one-page CV), keep facts that
other sections already state out of this section, and keep "source" on every experience bullet and project. If a
detail is missing from the documents, leave it out; you cannot ask questions here.

{RULES}

OUTPUT
Return ONLY a JSON object of the form {{"<section>": <new value>}} using exactly the same structure as that section
has in the current CV. No prose, no code fences."""


def ingest_user_message(kb_text: str, source_name: str, source_text: str) -> str:
    return (
        f"CURRENT KNOWLEDGE BASE\n-----\n{kb_text}\n-----\n\n"
        f"DOCUMENT: {source_name}\n-----\n{source_text}\n-----"
    )


def analyse_user_message(job_text: str, kb_text: str) -> str:
    return f"JOB POSTING\n-----\n{job_text}\n-----\n\nKNOWLEDGE BASE\n-----\n{kb_text}\n-----"


def compose_user_message(job_text: str, material: str) -> str:
    # Same markers as before, so the offline stand-in (fake_llm) can read the job and the material.
    return f"JOB POSTING\n-----\n{job_text}\n-----\n\nAPPLICANT DOCUMENTS\n-----\n{material}\n-----"


def section_user_message(
    job_text: str, corpus: str, cv_json: str, section: str, instruction: str
) -> str:
    extra = instruction.strip() or "Improve the fit to the job posting."
    return (
        f"JOB POSTING\n-----\n{job_text}\n-----\n\nAPPLICANT DOCUMENTS\n-----\n{corpus}\n-----\n\n"
        f"CURRENT CV (JSON)\n-----\n{cv_json}\n-----\n\n"
        f'Rewrite the section "{section}". Instruction from the applicant: {extra}'
    )
