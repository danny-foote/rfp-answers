---
name: fill-rfp-questionnaire
description: Fill out a blank client RFP question spreadsheet using the RFP Answers archive. Use whenever a client sends a questionnaire (a spreadsheet of questions Bounteous must answer) and the team wants a first-draft, fully tailored set of answers. Triggers on phrases like "fill out this RFP", "answer this questionnaire", "fill in these RFP questions", "draft answers for this RFP spreadsheet", or whenever a blank/empty RFP question spreadsheet is uploaded. This is the counterpart to solution-to-format — it consumes the archive that questionnaire-to-rfp-answers maintains.
---

# Fill RFP Questionnaire

Take a blank client RFP question spreadsheet and fill it with first-draft answers drawn from the RFP Answers archive, tailored to this specific RFP. Every answer is reviewable; nothing is auto-final.

## Inputs

- **The blank questionnaire** (required) — the client's spreadsheet of questions, in their format.
- **The RFP itself** (strongly recommended) — the surrounding RFP document, so answers can be comprehended and tailored to the broader ask. If only the questionnaire exists, proceed but note that tailoring is limited.

## Archive location

The archive lives in the `rfp-answers` repo, normally mounted under `~/Documents/GitHub/rfp-answers/`:
- `INDEX.md` — a compact catalog of every question (question · category · source · last_updated), grouped by competency. Read this first to shortlist matches; it points to which competency file each answer lives in.
- `competencies/*.md` — capability answers, searched by similarity. Open only the file(s) the index points you to.
- `reference/company-information.md` and `reference/team-roles.md` — static facts, injected directly (not similarity-matched).

## How to run

### Step 1: Confirm inputs (always ask for the RFP)

Before doing anything else, confirm what was provided. The questionnaire is required; the surrounding RFP/RFI document is not, but it materially improves tailoring, so **always ask for it explicitly**:

> "Is there an RFP/RFI document beyond this questionnaire? It lets me tailor answers to the actual scope, evaluation criteria, incumbent vendors, and timeline. If not, I'll build the context brief from the questionnaire alone and note that in the output."

Only proceed without the RFP once the user confirms there isn't one (or to proceed anyway). When the skill runs without the RFP, state that clearly in the Step 4 hand-off summary so the reviewer knows the answers were built from the questionnaire alone.

### Stage 0: Comprehend the RFP first

With inputs confirmed, build a context brief held in memory (do not save it). Follow the shared procedure in `sl-automations/knowledge/rfp-comprehension.md` (the sibling repo, also under `GitHub/`): classify the engagement archetype, extract key signals, and produce the brief — client name, client type, industry, the core ask, primary archetype, named technologies, constraints, evaluation criteria, and tone.

This brief governs every answer below: correct client name, RFP-appropriate framing, and answers that reflect the broader ask rather than generic library text. If the RFP was not provided, build as much of the brief as the questionnaire allows and flag the limitation.

### Step 2: Read the questions

```bash
python3 <RFP_ANSWERS_ROOT>/skills/fill-rfp-questionnaire/fill_questionnaire.py read \
    '<QUESTIONNAIRE_PATH>' '<WORK_DIR>/questions.json' [--sheet NAME --header-row N --question-col B]
```

The script auto-detects the question column; override with flags if needed. Inspect `questions.json` to confirm the questions were picked up correctly.

### Step 3: Answer each question against the archive

First, read `INDEX.md` (repo root) once — the full catalog of every archived question, grouped by competency. It is small enough to hold all candidate questions in view at once, which keeps matching complete as the archive grows. Use it to shortlist, per incoming question, the few archived questions that look closest, noting which competency file each lives in. Then open only those file(s) to read full answers — never read every competency file up front.

For each question:

1. **Static fact?** If the question asks for a company fact (address, incorporation, years in business, contact, certifications) or a team-role description, answer it directly from `reference/`. These are high confidence.
2. **Otherwise, use the index shortlist.** Open the competency file(s) the shortlisted questions live in and read their full answers. The index already points you to the right files; search across files when a topic is cross-cutting and the index shows candidates in more than one.
3. **Compute match confidence** (internal, never stored): how well the archive entry fits the question, weighing semantic match, freshness (`last_updated`), and provenance (`source`). This is the only place the word "confidence" applies.
4. **Always draft a best-effort answer.** A strong match is reused near-verbatim; weaker matches are synthesized from related entries.
5. **Tailor every answer using the Stage 0 brief**: insert the correct client name, drop clauses irrelevant to this RFP, match the framing and tone. Watch for stale facts flagged by an old `last_updated` and update or flag them.
6. **Set the Status label** from match confidence: high → `verbatim`, medium → `drafted`, low → `review`. `verbatim` means strong match with minimal editing expected, not pasted unchanged. Record the originating deal in the Source field.

Assemble an answers JSON:

```json
{"sheet": "<from questions.json>", "header_row": <n>, "question_col": <n>, "answer_col": "<existing answer column name, if any>",
 "answers": [
   {"row": 5, "answer": "...", "status": "verbatim", "source": "Shake Shack RFP"},
   {"row": 6, "answer": "...", "status": "review", "source": ""}
 ]}
```

`answer_col` is optional: set it to the questionnaire's existing answer column (e.g. "Vendor Response") to fill that column in place; omit it to add a new "Answer" column.

### Step 4: Write the completed questionnaire

```bash
python3 <RFP_ANSWERS_ROOT>/skills/fill-rfp-questionnaire/fill_questionnaire.py write \
    '<QUESTIONNAIRE_PATH>' '<WORK_DIR>/answers.json' '<OUTPUT_PATH>'
```

This writes a copy of the questionnaire with the answers, plus a `Status` column (`verbatim`/`drafted`/`review`) and a separate `Source` column so a reviewer sees certainty and provenance at a glance.

### Step 5: Hand off for review

Save the output to the outputs folder and present it. Summarize: how many answered verbatim vs. drafted vs. review, and which questions most need a human (the `review` ones). If no RFP was provided, state that the answers were built from the questionnaire alone. Remind the reviewer that every answer is a first draft.

## Principles

- Every answer is drafted; none is final. The Status column tells the reviewer how much scrutiny each needs.
- Do not invent capabilities Bounteous doesn't have. If nothing in the archive supports an answer, draft conservatively from the closest entries and mark it `review`.
- The archive is the source of truth for what Bounteous says; the Stage 0 brief is the source of truth for how to say it for this client.
