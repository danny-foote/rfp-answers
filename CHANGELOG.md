# Changelog

## 2026-05-29

- Created the `rfp-answers` repo (local-only sibling to `sl-automations`).
- Built `questionnaire-to-rfp-answers` skill: `extract_qa.py` loader + editable `label_map.json`.
- Seeded the archive from the piloted "RFP Q&A Repository" spreadsheet: 680 unique answers across 10 competency files; 52 company facts and the team-role catalog in `reference/`.
- Built `fill-rfp-questionnaire` skill: Stage 0 comprehension via the shared `sl-automations/knowledge/rfp-comprehension.md`, plus `fill_questionnaire.py` (read questions / write answers with Status + Source columns). Tested end-to-end on a sample questionnaire.
- Factored RFP comprehension into `sl-automations/knowledge/rfp-comprehension.md`; `rfp-to-solution` now references it as the single source of truth (its old inline Steps 1-2 replaced by a pointer).
- Packaged both skills as `.skill` files.
