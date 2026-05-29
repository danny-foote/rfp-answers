# Changelog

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
