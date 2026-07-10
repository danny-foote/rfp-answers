# RFP Answers

A local-only library of vetted RFP questionnaire answers, organized by Bounteous competency, plus two Claude Cowork skills that maintain and use it. Sibling to the `sl-automations` repo.

Many RFPs include questions a client wants answered — often for procurement due diligence. Filling these out by hand is slow and repetitive. This repo captures answers Bounteous has already written so they can be reused and tailored for new questionnaires.

This is the answer-level counterpart to `sl-automations`, which captures solution-level records of past engagements.

## Architecture

See `architecture.mermaid` for the system diagram. Lucid versions:
- Architecture flow: https://lucid.app/lucidchart/a71fdc77-ee79-4bc7-9d1b-dc61237e9a22/view
- Repo structure reference (tree + legend + inventory + rules): https://lucid.app/lucidchart/356259cf-2a50-4e1e-bdf1-56ae649d8daa/view

## Structure

```
rfp-answers/
├── competencies/      one .md file per Bounteous competency (the answer library)
├── reference/         static facts — company-information.md, team-roles.md
└── skills/
    ├── questionnaire-to-rfp-answers/   load/update the archive (extract_qa.py + label_map.json)
    └── fill-rfp-questionnaire/         fill a blank client RFP from the archive
```

## The two skills

**questionnaire-to-rfp-answers** — ingests completed RFP question-and-answer content in any format and writes structured entries into `competencies/` and `reference/`. Accepts filled spreadsheets (`.xlsx`, `.xlsm`), Word docs, PDFs, and PowerPoint decks — including a paired RFP document (questions) alongside a response deck or doc (answers). The counterpart to `proposal-to-solution-archive`.

**fill-rfp-questionnaire** — takes a blank client RFP questionnaire and fills it, drafting and tailoring each answer from the archive. The counterpart to `solution-to-format`. (Built second; depends on the RFP-comprehension step shared with `rfp-to-solution`.)

## Design decisions (why it works this way)

These are deliberate and worth preserving.

**Organized by competency, not by question or by deal.** Mirrors how Bounteous describes its capabilities and how people think when answering ("this is a QA question"). One file per question would create 700+ files and work against the goal that anyone can contribute.

**Static facts are separated out.** Company Information and Team Role Descriptions are reference files, not capability answers. The fill skill injects them directly rather than similarity-matching, because exact facts (address, incorporation) shouldn't be fuzzy-matched.

**Contributors do exactly two things: upload a file and run a skill.** They never edit the `.md` files. Uploading is itself the decision that the answers are vetted. This keeps the library democratic and the format consistent.

**The archive stores provenance only — no confidence/quality rating.** Each entry records source, last_updated, and links. There is intentionally no "confidence" field. Rating answers would be subjective and inconsistent across contributors. "Confidence" exists only inside the fill skill, computed at fill time as Claude's match certainty, never stored here.

**Dedup is by question identity, never by judging answer quality.** Newer does not mean better; a tailored older answer can beat a generic newer one. The update skill classifies each incoming question as unrelated (append), related-but-distinct (keep both — variety helps future matching), or near-duplicate (the only merge case). Even for near-duplicates it only auto-overwrites when one answer is a strict superset of the other; conflicting facts are flagged to `_review.md` for a human. Full logic is in the skill's SKILL.md.

**Load rule for source spreadsheets.** The "All Questions" master tab is the source of truth (it carries the Competency column), but it is not complete — per-competency tabs can hold questions found nowhere else (the Experience Design tab is the known case). The loader reads the master, then unions in tab-only questions using the tab name as competency, deduping on question text. Competency labels are normalized via an editable `label_map.json` (which, for example, collapses the three spellings of "Legal" and the casing variants of "Technology").

**For document and paired inputs.** When the input is a PDF, DOCX, or PPTX — or a pair of files where the RFP contains questions and a response deck contains answers — the skill extracts content via markitdown, pairs questions to answers by section heading or slide structure, classifies each pair to a competency using a topic-to-file mapping table in SKILL.md, and writes entries directly. The dedup rules are identical to the spreadsheet path.

**Local-only.** Like `sl-automations`, this repo has no remote. Commit, never push.

## Seed load

The first version was seeded from the piloted "RFP Q&A Repository" spreadsheet: 680 unique answers across 10 competency files, plus 52 company facts and the full team-role catalog.
