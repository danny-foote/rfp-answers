# Changelog

## 2026-06-25

- `questionnaire-to-rfp-answers` SKILL.md: expanded input support from spreadsheets-only to any format — PDF, DOCX, PPTX, and paired documents (RFP with questions + response with answers in separate files). New Step 1 detects which input pattern applies and routes accordingly; Steps 2–3 (loader script) are spreadsheet-only; Step 4 now includes a topic-to-competency classification table for document inputs where no tab name is available.
- README.md: updated skill description and design decisions to reflect multi-format support.
- architecture.mermaid: updated inputs subgraph to reflect PDF, DOCX, PPTX, and paired formats in addition to spreadsheets.
- Loaded 4 new entries from the Five Guys eCommerce RFP 2026 (PDF RFP + PPTX response, paired): AI tooling and front-end consolidation to `technology.md`; DevOps/QA/release engineering to `quality-assurance.md`; governance and operating model to `project-management.md`. Index regenerated: 684 questions.

## 2026-06-05

- Added the archive index (`INDEX.md`) and its generator (`skills/questionnaire-to-rfp-answers/build_index.py`). The index is a compact catalog of all 680 questions (question · category · source · last_updated) grouped by competency, so `fill-rfp-questionnaire` can scan one small file to shortlist matches before opening any competency file. This keeps matching complete as the archive grows, rather than silently looking at only the first N results. Generator is deterministic — rescans `competencies/*.md`; excludes `reference/` (injected directly) and `_review.md`.
- `questionnaire-to-rfp-answers` SKILL.md: new Step 5 regenerates `INDEX.md` after every load (commit step renumbered to Step 6).
- `fill-rfp-questionnaire` SKILL.md: Step 3 now reads `INDEX.md` first to shortlist candidate questions, then opens only the competency file(s) those candidates live in.

## 2026-05-29

- Created the `rfp-answers` repo (local-only sibling to `sl-automations`).
- Built `questionnaire-to-rfp-answers` skill: `extract_qa.py` loader + editable `label_map.json`.
- Seeded the archive from the piloted "RFP Q&A Repository" spreadsheet: 680 unique answers across 10 competency files; 52 company facts and the team-role catalog in `reference/`.
- Built `fill-rfp-questionnaire` skill: Stage 0 comprehension via the shared `sl-automations/knowledge/rfp-comprehension.md`, plus `fill_questionnaire.py` (read questions / write answers with Status + Source columns). Tested end-to-end on a sample questionnaire.
- Factored RFP comprehension into `sl-automations/knowledge/rfp-comprehension.md`; `rfp-to-solution` now references it as the single source of truth (its old inline Steps 1-2 replaced by a pointer).
- Packaged both skills as `.skill` files.
- Validated `fill-rfp-questionnaire` on a real RFI (Alkermes Adobe managed services): 10/10 answered, 8 drafted, 2 flagged for review where the archive lacked content (life-sciences scenario, transition methodology).
- Added `architecture.mermaid` (system diagram, mirrors the sl-automations style) and two Lucid boards linked from README: an architecture flow and a repo-structure reference (annotated file tree + Legend + Current Inventory + Repo Rules, mirroring the sl-automations reference board).
- `fill-rfp-questionnaire` Step 1 now explicitly asks for the RFP/RFI document (recommended, not required); hand-off notes when answers were built from the questionnaire alone. Writer now honors an existing answer column via optional `answer_col` (fills "Vendor Response" in place).
