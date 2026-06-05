---
name: questionnaire-to-rfp-answers
description: Load a completed RFP question-and-answer spreadsheet into the RFP Answers archive. Use whenever the team uploads a filled-out RFP questionnaire (a spreadsheet of questions Bounteous has already answered) to capture those answers for reuse. Triggers on phrases like "add this questionnaire to the RFP answers", "load these answers into the archive", "archive this RFP questionnaire", "update the RFP answers library", or whenever a spreadsheet of answered RFP questions is present. This is the counterpart to proposal-to-solution-archive — that skill captures how Bounteous built a solution; this one captures the questionnaire answers.
---

# Questionnaire to RFP Answers

Turn a completed RFP question-and-answer spreadsheet into structured entries in the RFP Answers archive. The archive is a library of vetted answers, organized by Bounteous competency, that the `fill-rfp-questionnaire` skill draws on to answer future RFP questionnaires.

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

One or more RFP question spreadsheets. Two recognized shapes:

- **Seed / repository format** (the original pilot repository): a master "All Questions" tab with a Competency column, plus per-competency tabs, plus Company Information and Team Role Descriptions reference tabs.
- **Single completed questionnaire**: a client's RFP question spreadsheet the team has filled in. Columns vary; identify the question, answer, and (if present) category and source columns.

## How to run

### Step 1: Confirm the file and the mode

Confirm the uploaded spreadsheet. Determine whether this is the initial **seed** load of the repository or a **merge** of a newly completed questionnaire into an existing archive. If the archive's `competencies/` folder is empty, it is a seed load; otherwise it is a merge.

Locate the `rfp-answers` repo root. It is normally mounted under `~/Documents/GitHub/rfp-answers/` (sibling to `sl-automations`). Confirm it exists before writing.

### Step 2: Review the label mapping

Open `skills/questionnaire-to-rfp-answers/label_map.json`. It maps spreadsheet competency labels and tab names to archive files and is meant to be reviewed and edited. If the incoming spreadsheet uses competency labels not present in the map, either add them to the map (preferred, if the competency is real) or let them route to `competencies/_review.md` for a human to place.

### Step 3: Run the loader

```bash
python3 <REPO_ROOT>/skills/questionnaire-to-rfp-answers/extract_qa.py '<SPREADSHEET_PATH>' '<REPO_ROOT>' --mode seed
```

Use `--mode seed` for the initial repository load (writes fresh files). Use `--mode merge` for a later questionnaire (adds new questions, applies the safe dedup cases automatically, routes conflicts to `_review.md`).

The loader applies the agreed **load rule**:
- The "All Questions" master tab is the source of truth (it carries the Competency column).
- The master tab is not complete — per-competency tabs can hold questions found in no other tab (the Experience Design tab is the known case). After the master tab, the loader unions in any question that appears only in a competency tab, using that tab's name as its competency.
- Dedup is on normalized question text.

### Step 4: Apply dedup decisions (merge mode)

When merging a new questionnaire, classify each incoming question against existing entries and act on the **tier**, not on a quality judgment:

1. **Unrelated** (no close match) → append as a new block.
2. **Related but distinct** (overlapping topic, different scope or a qualifier like "automated", "in healthcare") → **keep both**. Phrasing variety improves future matching; do not collapse.
3. **Near-duplicate** (same ask, just reworded) → the only case where merging is considered. Compare the two answers:
   - One answer is a strict **superset** of the other → keep the richer one, note the dropped source. (Safe to automate.)
   - Same facts, different wording → keep the existing entry, add the new source to its `source`, bump `last_updated`.
   - The answers **conflict** on a fact (different numbers or claims) → do **not** auto-resolve. Write both versions to `competencies/_review.md` for a human.

`last_updated` is a review signal for stale facts (e.g. "As of January 2022, 8 apps"), never an automatic trigger to overwrite.

### Step 5: Regenerate the index

The archive has a compact catalog at `INDEX.md` (repo root) that the `fill-rfp-questionnaire` skill reads first to shortlist matching questions before opening any competency file. It must be regenerated after every load so it never goes stale. Run:

```bash
python3 <REPO_ROOT>/skills/questionnaire-to-rfp-answers/build_index.py
```

The script is deterministic — it rescans every `competencies/*.md` file and rewrites `INDEX.md` with one line per question (question · category · source · last_updated), grouped by competency. Do not edit `INDEX.md` by hand. Confirm it printed the new question total.

### Step 6: Report and commit

Report the loader's summary (questions read, tab-only unioned, totals per file, any unmapped labels) and the new index total. Then commit to the local repo:

```bash
cd <REPO_ROOT> && git add -A && git commit -m "Load RFP answers from <source>"
```

Never push — this repo is local-only.

## Reference tabs

Company Information and Team Role Descriptions are written to `reference/` files, not competency files. They are static facts the fill skill injects directly rather than similarity-matching. The loader handles them automatically.
