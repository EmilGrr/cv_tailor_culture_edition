# Knowledge base and two-phase drafting

Replaces the one-shot draft (posting + all documents → CV). The applicant now sees what the posting asks for and
picks the evidence before any CV text is written.

## Decisions (agreed 2026-11-30)
- The knowledge base (KB) is a set of **fact cards grouped by topic**. A topic is a role, an education, an
  organisation, a project, a skill area or the applicant's profile (contact details, languages, digital tools).
  A card is one short, verifiable fact, worded for a CV, with the names of the documents it came from.
- **Ingestion is automatic, with a log.** The user can edit or delete any card afterwards in About me.
- **Original documents stay** as the ground truth. The KB is derived from them and can be rebuilt. The truth checks
  (`app/checks.py`) compare against the originals.
- **Phase 2 uses the picks plus basics**: the picked cards and added texts drive the content; contact details,
  education, languages and digital skills are filled in from the KB.

## Flow
1. **Ingest.** At the start of every analysis (and on demand in About me), every source that is new or changed since
   it was last ingested is merged into the KB, one LLM call per source. The model returns operations (add topic, add
   card, update card, merge cards, remove card), which code applies and logs. A deleted source is removed from every
   card's source list; cards left with no source are deleted.
2. **Analyse and match.** One LLM call gets the posting and all KB cards. It splits the posting into requests (krav,
   merit, personal quality, task), in the posting's order, and lists matching card ids per request, best first, with
   the strongest pre-selected.
3. **Match view.** One row per request: the request on the right, the matching cards on the left with checkboxes (one
   or more can be selected). The user can edit a card's wording for this application and add their own text to any
   request, whether or not it has matches. Choices are saved as they are made.
   Every added or edited text is also saved as a source ("Tillägg: <application>"), so the next ingestion merges it
   into the KB.
4. **Compose.** One LLM call writes the CV from the picks (edited wording where given), the added texts, the topic
   headers of the picked cards (role, employer, period) and the basics from the KB. Same rules as before
   (`prompts.RULES`), same CV JSON, then the existing Edit and PDF steps.

## Storage
- `data/kb.json`: `topics`, `cards`, `ingested` (source id → text hash) and `log` (newest first, capped).
- Applications gain `requests` (with `selected`, `edits` and `added` per request) and `stage`
  (`match` until the CV is composed, then `edit`).

## Evaluation (2026-11-30)

Two passes with three Sonnet subagents each acting as the model for every step (ingest each document, analyse, compose), on the Skansen museum-assistant posting and a fictional textile graduate. The simulated applicant kept the suggested picks and added one text to the folk-costume merit.

Pass 1 (prompts as built): A 85, B 85, C 86
- Ingest: first person and "lärde mig" in cards, copied into CVs; org topic header repeated the org name.
- Analyse: personal qualities never pre-ticked (traced numbers / pest flag only "partial") -> pest-detection proof lost in all 3; board role not ticked -> "Medlem"/"Kursdeltagare".
- Compose: core skills capitalised (A, C); A 2 pages in Compact.
Fixes: no pronouns / "did not learned" / qualifier on same card / org topic structure (ingest); qualities shown by facts = direct, coverage across requests (analyse); role from header, cards are raw material, case check (compose); header dedupe in code.
Pass 2: A 89, B 93, C 89
- All: no pronouns or "lärde sig"; pest proof and traced numbers back in every CV; qualifiers intact; numbers all in sources.
- A, C: board role still not ticked when the org topic is named after the association; C invented period "2019–2024" for the association entry.
- A, C: 2 pages in Compact (bullets 20-25 words; C one 25-word bullet flagged by checks).
Final fixes after pass 2 (not re-run): board role = direct for related merit (analyse); period never spanned, bullets near 15 words when many picks (compose).
Pass 3 (with the final fixes): A 92, B 94, C 94
- All: board role picked and shown as "Sekreterare i styrelsen" (also named in two summaries); pest proof and traced numbers present; no pronouns, "lärde sig" or invented periods; qualifiers intact; numbers all in sources; no check warnings.
- Minor: A merges two ideas into one 22-word side-role bullet; titles vary ("Samlingsassistent med inriktning textil", "Textilvetare och samlingsassistent").
- Length: in Compact, only the references line (A: also the end of digital skills) spills onto page 2; Classic is 2 pages.
