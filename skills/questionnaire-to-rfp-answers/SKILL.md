---
name: questionnaire-to-rfp-answers
description: Load completed RFP question-and-answer content into the RFP Answers archive. Accepts any combination of file formats — filled questionnaire spreadsheets (.xlsx, .xlsm), Word docs (.docx), PDFs, and PowerPoint decks (.pptx) — including a paired RFP document (questions) alongside a response deck or doc (answers). Use whenever the team uploads completed RFP materials to capture those answers for reuse. Triggers on phrases like "add this questionnaire to the RFP answers", "load these answers into the archive", "archive this RFP questionnaire", "update the RFP answers library", "add this RFP and response to the archive", or whenever answered RFP materials are present in any format. This is the counterpart to proposal-to-solution-archive — that skill captures how Bounteous built a solution; this one captures the questionnaire answers.
---

# Questionnaire to RFP Answers

Turn completed RFP question-and-answer content — in any format — into structured entries in the RFP Answers archive. The archive is a library of vetted answers, organized by Bounteous competency, that the `fill-rfp-questionnaire` skill draws on to answer future RFP questionnaires.

## Operating principles

- **Contributors do two things only: upload a file and run this skill.** Uploading is itself the decision that the answers are vetted and belong in the library. No one edits the archive `.md` files by hand — this skill maintains them.
- **The archive stores provenance only**, never a quality or "confidence" rating. Each entry records its source deal, last-updated date, and links. ("Confidence" is a concept used only by the `fill-rfp-questionnaire` skill, at fill time, as its own match certainty — it is never stored here.)
- **Never auto-judge answer quality, and never assume newer means better.** Merge decisions are driven by question identity, not by judging which answer is "better." See the dedup rules below.

## Archive location and shape

The archive lives in the `rfp-answers` repo (local-only — commit, never push). Structure:

```
rfp-answers/
  competencies/        one file per Bounteous competency (technology.md, etc.)
  reference/           static facts: company-information.md, team-roles.md
  skills/
    questionnaire-to-rfp-answers/   this skill, with extract_qa.py + label_map.json
    fill-rfp-questionnaire/
```

Each competency entry is a structured block:

```markdown
### <the question>
- category: <category>
- source: <originating deal>
- last_updated: <YYYY-MM-DD>
- links: <any reference links>

<the answer>
```

## Inputs

This skill accepts multiple input formats and combinations:

- **Filled questionnaire spreadsheet** (`.xlsx`, `.xlsm`): a client's RFP question spreadsheet the team has filled in, or the seed repository format (master "All Questions" tab + per-competency tabs). Questions and answers are in the same file.
- **Single self-contained document** (`.pdf`, `.docx`, `.pptx`): a document that contains both questions and answers together — e.g., a completed Word questionnaire, or a response deck where each slide restates the question and then answers it.
- **Paired documents — questions + answers in separate files**: the client's RFP (questions) in one file and Bounteous's response in another. Any combination of formats is valid: PDF RFP + PPTX response, DOCX RFP + DOCX response, etc. The skill reads both files, matches questions to answers, and writes the combined Q&A pairs into the archive.

Multiple files can be uploaded in a single run. If the intent is ambiguous — e.g., two PDFs uploaded with no explanation — ask the user whether they are a pair (questions + answers) or independent self-contained documents.

## How to run

### Step 1: Identify the input format and mode

Examine the uploaded files and determine which input pattern applies:

**Spreadsheet input** → proceed to Step 2 (label mapping) then Step 3 (run the loader script).

**Single self-contained document (PDF / DOCX / PPTX)** → skip Steps 2–3. Use `markitdown` to extract the text, then identify Q&A pairs directly from the content. Questions and answers appear together — look for labeled sections, slide structures where the question is stated before the answer, or a clear Q&A layout. Proceed to Step 4 (dedup and write entries manually).

**Paired documents (RFP + response)** → skip Steps 2–3. Use `markitdown` to read both files. From the RFP, extract the questions (look for "Narrative questions", "Response requirements", numbered question lists, or section prompts). From the response document, extract the answers (match by section heading, slide title, or question restatement). Pair each question with its answer. Proceed to Step 4 (dedup and write entries manually).

In all cases, also determine whether this is an initial **seed** load (archive `competencies/` folder is empty) or a **merge** into an existing archive.

Locate the `rfp-answers` repo root — normally mounted at `~/Documents/GitHub/rfp-answers/`. Confirm it exists before writing.

Use `markitdown` to extract text from PDF, DOCX, and PPTX files:

```bash
pip install "markitdown[pptx,pdf,docx]" -q --break-system-packages
python -m markitdown '<FILE_PATH>'
```

### Step 2: Review the label mapping (spreadsheet input only)

Open `skills/questionnaire-to-rfp-answers/label_map.json`. It maps spreadsheet competency labels and tab names to archive files and is meant to be reviewed and edited. If the incoming spreadsheet uses competency labels not present in the map, either add them to the map (preferred, if the competency is real) or let them route to `competencies/_review.md` for a human to place.

### Step 3: Run the loader (spreadsheet input only)

```bash
python3 <REPO_ROOT>/skills/questionnaire-to-rfp-answers/extract_qa.py '<SPREADSHEET_PATH>' '<REPO_ROOT>' --mode seed
```

Use `--mode seed` for the initial repository load (writes fresh files). Use `--mode merge` for a later questionnaire (adds new questions, applies the safe dedup cases automatically, routes conflicts to `_review.md`).

The loader applies the agreed **load rule**:
- The "All Questions" master tab is the source of truth (it carries the Competency column).
- The master tab is not complete — per-competency tabs can hold questions found in no other tab (the Experience Design tab is the known case). After the master tab, the loader unions in any question that appears only in a competency tab, using that tab's name as its competency.
- Dedup is on normalized question text.

### Step 4: Apply dedup decisions and write entries

For spreadsheet input, the loader handles this automatically. For document and paired-document input, do this manually for each extracted Q&A pair.

First, classify each question against existing entries in the target competency file and act on the **tier**:

1. **Unrelated** (no close match) → append as a new block.
2. **Related but distinct** (overlapping topic, different scope or a qualifier like "automated", "in healthcare") → **keep both**. Phrasing variety improves future matching; do not collapse.
3. **Near-duplicate** (same ask, just reworded) → the only case where merging is considered. Compare the two answers:
   - One answer is a strict **superset** of the other → keep the richer one, note the dropped source. (Safe to automate.)
   - Same facts, different wording → keep the existing entry, add the new source to its `source`, bump `last_updated`.
   - The answers **conflict** on a fact (different numbers or claims) → do **not** auto-resolve. Write both versions to `competencies/_review.md` for a human.

`last_updated` is a review signal for stale facts (e.g. "As of January 2022, 8 apps"), never an automatic trigger to overwrite.

**Classifying questions to competency files** (for document input, where no tab name is available): use judgment based on the question topic. Common mappings:

| Topic area | Competency file |
|---|---|
| AI tooling, infrastructure, platforms, architecture, DevOps environment | `technology.md` |
| Testing, QA, release engineering, defect management | `quality-assurance.md` |
| Governance, project ceremonies, KPIs, reporting, escalation | `project-management.md` |
| Pricing, rates, change control, commercial terms | `strategy.md` |
| Analytics, attribution, measurement, dashboards | `analytics.md` |
| Loyalty, ordering, eCommerce, platform integrations | `commerce.md` |
| UX, design, accessibility, research | `experience-design.md` |
| Growth, SEO, paid, CRM campaigns | `growth-marketing.md` |
| Security, compliance, privacy, legal | `legal-security.md` |
| Company background, credentials, certifications, team bios | `about-bounteous.md` |

When a question spans multiple competencies, place it in the most specific one and note the overlap in the entry body.

### Step 5: Regenerate the index

The archive has a compact catalog at `INDEX.md` (repo root) that the `fill-rfp-questionnaire` skill reads first to shortlist matching questions before opening any competency file. It must be regenerated after every load so it never goes stale. Run:

```bash
python3 <REPO_ROOT>/skills/questionnaire-to-rfp-answers/build_index.py
```

The script is deterministic — it rescans every `competencies/*.md` file and rewrites `INDEX.md` with one line per question (question · category · source · last_updated), grouped by competency. Do not edit `INDEX.md` by hand. Confirm it printed the new question total.

### Step 6: Report and commit

Report the summary: questions read, how they were extracted (spreadsheet / document / paired), totals per competency file, any unmapped or routed-to-review entries, and the new index total. Then commit to the local repo:

```bash
cd <REPO_ROOT> && git add -A && git commit -m "Load RFP answers from <source>"
```

Never push — this repo is local-only.

## Reference tabs (spreadsheet input)

Company Information and Team Role Descriptions tabs in seed spreadsheets are written to `reference/` files, not competency files. They are static facts the fill skill injects directly rather than similarity-matching. The loader handles them automatically.

For document input, if the source contains static company facts (address, headcount, certifications), write those to `reference/company-information.md` rather than a competency file.
