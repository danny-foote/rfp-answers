#!/usr/bin/env python3
"""
fill_questionnaire.py — read questions from a client RFP spreadsheet, and write
tailored answers back with Status and Source columns.

Two subcommands:

  read   Dump the questionnaire's questions to a JSON working file so Claude can
         match and draft each answer against the archive.
             python3 fill_questionnaire.py read <questionnaire.xlsx> <out.json> \
                 [--sheet NAME] [--header-row N] [--question-col LETTER_OR_NAME]

  write  Apply a JSON of answers back into a copy of the questionnaire, adding
         an "Answer" (if absent), "Status", and "Source" column.
             python3 fill_questionnaire.py write <questionnaire.xlsx> <answers.json> <out.xlsx>

The answers JSON is a list of objects:
  {"row": <1-based row>, "answer": "...", "status": "verbatim|drafted|review", "source": "..."}

Claude does the matching, confidence scoring, and tailoring between read and write.
Status maps Claude's internal match confidence: high->verbatim, medium->drafted, low->review.
"""
import sys, json, argparse, string, shutil
import openpyxl
from openpyxl.utils import get_column_letter, column_index_from_string


def col_to_idx(spec, header_map):
    """Resolve a column spec (a letter like 'B', or a header name) to a 1-based index."""
    if spec is None:
        return None
    s = str(spec).strip()
    if s.upper() in header_map:
        return header_map[s.upper()]
    if all(c in string.ascii_letters for c in s):
        return column_index_from_string(s.upper())
    raise SystemExit(f"Could not resolve column '{spec}'")


def build_header_map(ws, header_row):
    hm = {}
    for cell in ws[header_row]:
        if cell.value is not None:
            hm[str(cell.value).strip().upper()] = cell.column
    return hm


def guess_question_col(ws, header_row):
    """Pick the column whose header looks like a question column, else the column
    with the longest average text."""
    hm = build_header_map(ws, header_row)
    for key in ("QUESTION", "QUESTIONS", "REQUIREMENT", "ITEM"):
        if key in hm:
            return hm[key]
    # fallback: longest average text in first few columns
    best, best_len = None, -1
    for col in range(1, min(ws.max_column, 8) + 1):
        vals = [ws.cell(row=r, column=col).value for r in range(header_row + 1, min(ws.max_row, header_row + 40) + 1)]
        texts = [str(v) for v in vals if v]
        if not texts:
            continue
        avg = sum(len(t) for t in texts) / len(texts)
        if avg > best_len:
            best, best_len = col, avg
    return best


def cmd_read(args):
    wb = openpyxl.load_workbook(args.spreadsheet, data_only=True)
    ws = wb[args.sheet] if args.sheet else wb[wb.sheetnames[0]]
    header_row = args.header_row
    hm = build_header_map(ws, header_row)
    qcol = col_to_idx(args.question_col, hm) if args.question_col else guess_question_col(ws, header_row)
    if not qcol:
        raise SystemExit("Could not find a question column; pass --question-col")
    out = {
        "sheet": ws.title,
        "header_row": header_row,
        "question_col": qcol,
        "question_col_letter": get_column_letter(qcol),
        "questions": [],
    }
    for r in range(header_row + 1, ws.max_row + 1):
        v = ws.cell(row=r, column=qcol).value
        if v and str(v).strip():
            out["questions"].append({"row": r, "question": str(v).strip()})
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Sheet: {ws.title}")
    print(f"Question column: {get_column_letter(qcol)} (index {qcol})")
    print(f"Questions found: {len(out['questions'])}")
    print(f"Wrote {args.out}")


def cmd_write(args):
    with open(args.answers) as f:
        answers = json.load(f)
    # answers may be a list or {"answers":[...]}
    if isinstance(answers, dict):
        meta = answers
        rows = answers.get("answers", [])
    else:
        meta = {}
        rows = answers

    shutil.copyfile(args.spreadsheet, args.out)
    wb = openpyxl.load_workbook(args.out)
    sheet = meta.get("sheet")
    ws = wb[sheet] if sheet and sheet in wb.sheetnames else wb[wb.sheetnames[0]]
    header_row = meta.get("header_row", 1)
    qcol = meta.get("question_col", guess_question_col(ws, header_row))

    # Find or create Answer / Status / Source columns
    hm = build_header_map(ws, header_row)
    def ensure_col(name):
        if name.upper() in hm:
            return hm[name.upper()]
        col = ws.max_column + 1
        ws.cell(row=header_row, column=col, value=name)
        hm[name.upper()] = col
        return col

    if meta.get("answer_col"):
        ans_col = col_to_idx(meta["answer_col"], hm)
    else:
        ans_col = hm.get("ANSWER") or hm.get("RESPONSE") or hm.get("VENDOR RESPONSE") or ensure_col("Answer")
    status_col = ensure_col("Status")
    source_col = ensure_col("Source")

    n = 0
    for item in rows:
        r = item["row"]
        ws.cell(row=r, column=ans_col, value=item.get("answer", ""))
        ws.cell(row=r, column=status_col, value=item.get("status", ""))
        ws.cell(row=r, column=source_col, value=item.get("source", ""))
        n += 1
    wb.save(args.out)
    print(f"Wrote {n} answers to {args.out}")
    print(f"Answer col: {get_column_letter(ans_col)}, Status: {get_column_letter(status_col)}, Source: {get_column_letter(source_col)}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read")
    r.add_argument("spreadsheet")
    r.add_argument("out")
    r.add_argument("--sheet")
    r.add_argument("--header-row", type=int, default=1)
    r.add_argument("--question-col")
    r.set_defaults(func=cmd_read)
    w = sub.add_parser("write")
    w.add_argument("spreadsheet")
    w.add_argument("answers")
    w.add_argument("out")
    w.set_defaults(func=cmd_write)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
