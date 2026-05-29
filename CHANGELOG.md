# Changelog

## 2026-05-29

- Created the `rfp-answers` repo (local-only sibling to `sl-automations`).
- Built `questionnaire-to-rfp-answers` skill: `extract_qa.py` loader + editable `label_map.json`.
- Seeded the archive from the piloted "RFP Q&A Repository" spreadsheet: 680 unique answers across 10 competency files; 52 company facts and the team-role catalog in `reference/`.
- `fill-rfp-questionnaire` skill: planned, not yet built. Depends on factoring the RFP-comprehension step out of `sl-automations/skills/rfp-to-solution`.
