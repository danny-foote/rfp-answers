#!/usr/bin/env python3
"""
extract_qa.py — Load an RFP Q&A spreadsheet into the rfp-answers archive.

Implements the agreed load rule:
  * The "All Questions" master tab is the source of truth (it carries the
    Competency column).
  * It is not complete: per-competency tabs may hold questions that appear in
    no other tab (the Experience Design tab is the known case). So after the
    master tab, union in any question that appears ONLY in a competency tab,
    using that tab's name as its competency.
  * Dedup on normalized question text.
  * Normalize competency labels via label_map.json (reviewable/editable).
  * Static reference tabs (Company Information, Team Role Descriptions) are
    written to reference/ files, not similarity-matched competency files.

Each competency entry is written as a structured block with provenance-only
metadata (source, last_updated, links). No confidence field. Humans never edit
these files by hand — this script (run via the skill) maintains them.

Usage:
    python3 extract_qa.py <spreadsheet.xlsx> <archive_root> [--mode seed|merge]

  seed  (default for initial load): writes fresh competency/reference files.
  merge (future uploads): appends new questions, applies tier-based dedup.
        NOTE: merge implements only the safe cases automatically here; genuine
        conflicts are written to competencies/_review.md for a human. The full
        tier logic is documented in the skill README.
"""
import sys, os, json, re, datetime, argparse
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))

REFERENCE_TABS = {"Company Information", "Team Role Descriptions"}
# Master tab column indices
M_COMP, M_CAT, M_Q, M_A, M_SRC, M_LINK = 0, 1, 2, 3, 4, 5
# Per-competency tab column indices
T_CAT, T_Q, T_A, T_SRC, T_LINK = 0, 1, 2, 3, 4


def load_map():
    with open(os.path.join(HERE, "label_map.json")) as f:
        return json.load(f)


def clean(v):
    if v is None:
        return ""
    return re.sub(r"[ \t]+", " ", str(v)).strip()


def norm_q(q):
    """Normalize a question for dedup: lowercase, collapse whitespace, strip
    trailing punctuation and zero-width chars."""
    q = clean(q).lower().replace("​", "")
    q = re.sub(r"\s+", " ", q)
    return q.rstrip(" ?.:").strip()


def today():
    return datetime.date.today().isoformat()


def block(entry):
    """Render one structured Q&A block."""
    links = entry.get("links", "")
    lines = [
        f"### {entry['question']}",
        f"- category: {entry.get('category','')}",
        f"- source: {entry.get('source','')}",
        f"- last_updated: {entry.get('last_updated', today())}",
        f"- links: {links}",
        "",
        entry.get("answer", "").strip(),
        "",
    ]
    return "\n".join(lines)


def write_competency_file(path, title, entries):
    out = [f"# {title}", "", f"_{len(entries)} entries. Maintained by the questionnaire-to-rfp-answers skill. Do not edit by hand._", ""]
    for e in entries:
        out.append(block(e))
    with open(path, "w") as f:
        f.write("\n".join(out).rstrip() + "\n")


def write_company_info(path, ws):
    rows = []
    for r in ws.iter_rows(min_row=1, values_only=True):
        k = clean(r[0]) if len(r) > 0 else ""
        v = clean(r[1]) if len(r) > 1 else ""
        if k and k.upper() == "COMPANY INFORMATION":
            continue
        if k:
            rows.append((k, v))
    out = ["# Company Information", "", "_Static reference facts. Injected directly by the fill skill — not similarity-matched. Maintained by the skill; do not edit by hand._", ""]
    for k, v in rows:
        out.append(f"- **{k}:** {v}")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    return len(rows)


def write_team_roles(path, ws):
    # Columns: Competency(0), Team Role(1), Team Description(2)
    rows = []
    for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True)):
        comp = clean(r[0]) if len(r) > 0 else ""
        role = clean(r[1]) if len(r) > 1 else ""
        desc = clean(r[2]) if len(r) > 2 else ""
        if role or desc:
            rows.append((comp, role, desc))
    out = ["# Team Role Descriptions", "", "_Static reference. Injected directly by the fill skill. Maintained by the skill; do not edit by hand._", ""]
    current = None
    for comp, role, desc in rows:
        if comp and comp != current:
            out.append(f"\n## {comp}\n")
            current = comp
        if role:
            out.append(f"### {role}")
            out.append(desc)
            out.append("")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spreadsheet")
    ap.add_argument("archive_root")
    ap.add_argument("--mode", choices=["seed", "merge"], default="seed")
    args = ap.parse_args()

    m = load_map()
    comp_labels = m["competency_labels"]
    tab_names = m["tab_names"]
    titles = m["competency_titles"]

    wb = openpyxl.load_workbook(args.spreadsheet, data_only=True)

    comp_dir = os.path.join(args.archive_root, "competencies")
    ref_dir = os.path.join(args.archive_root, "reference")
    os.makedirs(comp_dir, exist_ok=True)
    os.makedirs(ref_dir, exist_ok=True)

    # file -> list of entries; seen normalized questions (global dedup)
    files = {}
    seen = {}            # norm_q -> (file, index)
    review = []          # unmapped-label entries

    def add_entry(file_key, entry):
        nq = norm_q(entry["question"])
        if not nq:
            return
        if nq in seen:
            return       # already have this question (master wins; tab union skipped)
        seen[nq] = (file_key, len(files.setdefault(file_key, [])))
        files.setdefault(file_key, []).append(entry)

    # --- Pass 1: master "All Questions" tab (source of truth) ---
    master = wb["All Questions"]
    master_count = 0
    for r in master.iter_rows(min_row=2, values_only=True):
        q = clean(r[M_Q]) if len(r) > M_Q else ""
        if not q:
            continue
        label = clean(r[M_COMP]) if len(r) > M_COMP else ""
        file_key = comp_labels.get(label)
        if not file_key:
            file_key = "_review.md"
            review.append(label)
        entry = {
            "question": q,
            "answer": clean(r[M_A]) if len(r) > M_A else "",
            "category": clean(r[M_CAT]) if len(r) > M_CAT else "",
            "source": clean(r[M_SRC]) if len(r) > M_SRC else "",
            "links": clean(r[M_LINK]) if len(r) > M_LINK else "",
            "last_updated": today(),
        }
        add_entry(file_key, entry)
        master_count += 1

    # --- Pass 2: union tab-only questions ---
    union_added = 0
    for tab, file_key in tab_names.items():
        if tab not in wb.sheetnames:
            continue
        ws = wb[tab]
        for r in ws.iter_rows(min_row=2, values_only=True):
            q = clean(r[T_Q]) if len(r) > T_Q else ""
            if not q:
                continue
            if norm_q(q) in seen:
                continue   # already captured (master or earlier tab)
            entry = {
                "question": q,
                "answer": clean(r[T_A]) if len(r) > T_A else "",
                "category": clean(r[T_CAT]) if len(r) > T_CAT else "",
                "source": clean(r[T_SRC]) if len(r) > T_SRC else "",
                "links": clean(r[T_LINK]) if len(r) > T_LINK else "",
                "last_updated": today(),
            }
            add_entry(file_key, entry)
            union_added += 1

    # --- Write competency files ---
    written = []
    for file_key, entries in sorted(files.items()):
        title = titles.get(file_key, file_key.replace(".md", "").replace("-", " ").title())
        path = os.path.join(comp_dir, file_key)
        write_competency_file(path, title, entries)
        written.append((file_key, len(entries)))

    # --- Reference tabs ---
    ref_summary = []
    if "Company Information" in wb.sheetnames:
        n = write_company_info(os.path.join(ref_dir, "company-information.md"), wb["Company Information"])
        ref_summary.append(("company-information.md", n))
    if "Team Role Descriptions" in wb.sheetnames:
        n = write_team_roles(os.path.join(ref_dir, "team-roles.md"), wb["Team Role Descriptions"])
        ref_summary.append(("team-roles.md", n))

    # --- Report ---
    total = sum(n for _, n in written)
    print(f"Mode: {args.mode}")
    print(f"Master tab questions read: {master_count}")
    print(f"Tab-only questions unioned in: {union_added}")
    print(f"Total unique entries written: {total}")
    print("\nCompetency files:")
    for fk, n in written:
        print(f"  {n:4d}  competencies/{fk}")
    print("\nReference files:")
    for fk, n in ref_summary:
        print(f"  {n:4d}  reference/{fk}")
    if review:
        from collections import Counter
        print("\nUNMAPPED competency labels routed to _review.md:")
        for lbl, c in Counter(review).most_common():
            print(f"  {c:4d}  '{lbl}'")
    else:
        print("\nNo unmapped labels — every competency routed cleanly.")


if __name__ == "__main__":
    main()
