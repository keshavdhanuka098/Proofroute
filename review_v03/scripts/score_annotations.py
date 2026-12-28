#!/usr/bin/env python3
"""Agreement between two submitted reviewer workbooks. Never edits datasets or submissions.

  python -I score_annotations.py R1.xlsx R2.xlsx --key ../coordinator/ITEM_KEY.csv \
      --audit ../coordinator/audit_priority_queue.csv --out results/

Submissions are checked against the blank sheets in ../reviewer_1 and ../reviewer_2 (override with --issued).
Add --fill-adjudication ../coordinator/adjudication.xlsx to write a pre-filled copy into --out."""
import argparse, collections, csv, datetime, json, re, sys
from pathlib import Path
from openpyxl import load_workbook

CONTRADICTIONS = ["Numerical contradiction","Date and timeline contradiction","Entity contradiction",
                  "Factual contradiction","Logical contradiction"]
TABS = {"Evidence": ["SUPPORTED","PARTIALLY_SUPPORTED","UNSUPPORTED","CONTRADICTED","UNVERIFIABLE","REJECT_SOURCE"],
        "Contradiction": CONTRADICTIONS + ["Contextual disagreement","AGREE","NOT_COMPARABLE","REJECT_SOURCE"]}
TASK = {"Evidence":"EV", "Contradiction":"CT"}
BASIS = ["GENUINE","DATE","DEFINITION","SCOPE","METHOD"]
SOURCE = ["VERIFIED","PASSAGE_NOT_FOUND","PASSAGE_ALTERED","PAGE_INACCESSIBLE","LINK_WITHHELD","NOT_CHECKED"]
REJECTABLE = {"PASSAGE_NOT_FOUND","PASSAGE_ALTERED"}
INPUTS = {"Evidence": ["source_check","human_label","reviewer_notes"],
          "Contradiction": ["source_check","a_matches_passage","b_matches_passage","contradiction_basis",
                            "human_label","reviewer_notes"]}
NAME, DATE, INDEPENDENT = "reviewer_name", "review_date (YYYY-MM-DD)", "I worked independently (yes/no)"

class Invalid(Exception):
    pass

def text(v):
    return "" if v is None else str(v).strip()

def flat(v):
    # Spreadsheet programs may rewrite line endings on save.
    return " ".join(text(v).split())

def open_book(path):
    # Read-only mode matters: a normal load copies hyperlink targets into empty cells.
    try:
        wb = load_workbook(path, read_only=True)
    except Exception as e:
        raise Invalid(f"{path}: not a readable .xlsx workbook ({type(e).__name__})")
    if sorted(wb.sheetnames) != sorted(["START_HERE", *TABS]):
        raise Invalid(f"{path}: expected tabs START_HERE, Evidence, Contradiction; found {wb.sheetnames}")
    return wb

def table(ws, path):
    rows = ws.iter_rows()
    header = [text(c.value) for c in next(rows, [])]
    if len(set(header)) != len(header) or "item_id" not in header:
        raise Invalid(f"{path}: {ws.title} header row is damaged")
    out = []
    for cells in rows:
        if all(c.value in (None, "") for c in cells):
            continue
        out.append((dict(zip(header, (c.value for c in cells))),
                    [h for h, c in zip(header, cells) if c.data_type == "f"]))
    return header, out

def review_date(value):
    if isinstance(value, datetime.datetime):
        return value.date().isoformat()
    value = text(value)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return datetime.date.fromisoformat(value).isoformat()
    except ValueError:
        return None

def row_errors(tab, d):
    label, source = text(d["human_label"]), text(d["source_check"])
    errors = []
    if label and label not in TABS[tab]:
        errors.append(f"invalid human_label {label!r}")
    if source and source not in SOURCE:
        errors.append(f"invalid source_check {source!r}")
    if label == "REJECT_SOURCE" and source and source not in REJECTABLE:
        errors.append("REJECT_SOURCE needs source_check PASSAGE_NOT_FOUND or PASSAGE_ALTERED")
    if tab == "Contradiction":
        basis = text(d["contradiction_basis"])
        for f in ("a_matches_passage", "b_matches_passage"):
            if text(d[f]) not in ("", "YES", "NO"):
                errors.append(f"invalid {f} {text(d[f])!r}")
        if basis and basis not in BASIS:
            errors.append(f"invalid contradiction_basis {basis!r}")
        elif basis and label:
            allowed = (["GENUINE"] if label in CONTRADICTIONS
                       else BASIS[1:] if label == "Contextual disagreement" else [])
            if basis not in allowed:
                errors.append(f"basis {basis} is not allowed with label {label!r}")
    return errors

def missing_fields(tab, d):
    need = ["human_label", "source_check"]
    if tab == "Contradiction":
        need += ["a_matches_passage", "b_matches_passage"]
        if text(d["human_label"]) in CONTRADICTIONS + ["Contextual disagreement"]:
            need.append("contradiction_basis")
    return [f for f in need if not text(d[f])]

def read(path, issued_path, assigned):
    """Return one validated submission. `assigned` maps item_id to its tab, from the key and audit queue."""
    wb, issued = open_book(path), open_book(issued_path)
    meta = {text(r[0]): r[1] for r in wb["START_HERE"].iter_rows(max_col=2, values_only=True) if r[0]}
    name, date = flat(meta.get(NAME)), review_date(meta.get(DATE))
    errors = []
    if not name:
        errors.append(f"START_HERE: {NAME} is empty")
    if not date:
        errors.append(f"START_HERE: {DATE} is not a valid date")
    if text(meta.get(INDEPENDENT)).lower() != "yes":
        errors.append("START_HERE: independence is not attested with 'yes'")

    items = {}
    for tab in TABS:
        header, rows = table(wb[tab], path)
        issued_header, issued_rows = table(issued[tab], issued_path)
        if header != issued_header:
            errors.append(f"{tab}: columns differ from the issued sheet")
            continue
        originals = {d["item_id"]: d for d, _ in issued_rows}
        expected = {i for i, t in assigned.items() if t == tab}
        if set(originals) != expected:
            raise Invalid(f"{issued_path}: issued {tab} sheet does not match the key and audit queue")
        seen = collections.Counter(text(d["item_id"]) for d, _ in rows)
        errors += [f"{tab}: duplicate item_id {i}" for i, n in seen.items() if n > 1]
        errors += [f"{tab}: item {i or '(blank id)'} is not assigned to this reviewer and task"
                   for i in sorted(set(seen) - expected)]
        errors += [f"{tab}: assigned item {i} is missing" for i in sorted(expected - set(seen))]
        for d, formulas in rows:
            iid = text(d["item_id"])
            if iid not in expected:
                continue
            where = f"{tab} {iid}"
            if formulas:
                errors.append(f"{where}: formulas are not accepted ({', '.join(formulas)})")
                continue
            changed = [h for h in header if h not in INPUTS[tab] and flat(d[h]) != flat(originals[iid][h])]
            if changed:
                errors.append(f"{where}: issued content was edited ({', '.join(changed)})")
            errors += [f"{where}: {e}" for e in row_errors(tab, d)]
            items[iid] = dict(tab=tab, label=text(d["human_label"]), source=text(d["source_check"]),
                              basis=text(d.get("contradiction_basis")), missing=missing_fields(tab, d))
    if errors:
        more = f"\n  ... and {len(errors) - 20} more" if len(errors) > 20 else ""
        raise Invalid(f"{path}: {len(errors)} problem(s)\n  " + "\n  ".join(errors[:20]) + more)
    return {"name": name, "items": items}

def stats(pairs, labels):
    n = len(pairs)
    if not n:
        return {"n":0,"percent_agreement":None,"disagreement_rate":None,"cohens_kappa":None,"per_label":{},"confusion":[]}
    a = collections.Counter(x for x, _ in pairs)
    b = collections.Counter(y for _, y in pairs)
    both = collections.Counter(x for x, y in pairs if x == y)
    po = sum(both.values()) / n
    pe = sum(a[l] * b[l] for l in labels) / n**2
    return {"n": n, "percent_agreement": po, "disagreement_rate": 1 - po,
            # Kappa is undefined when both reviewers used one identical label throughout.
            "cohens_kappa": None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe),
            "per_label": {l: {"r1": a[l], "r2": b[l], "both": both[l], "specific_agreement": 2*both[l] / (a[l]+b[l])}
                          for l in labels if a[l] + b[l]},
            "confusion": [{"r1": x, "r2": y, "count": c} for (x, y), c in sorted(collections.Counter(pairs).items())]}

def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def compare(case, tab, x, y):
    complete = not (x["missing"] or y["missing"])
    if not complete:
        state = "INCOMPLETE"
    elif x["label"] != y["label"]:
        state = "LABEL_DISAGREEMENT"
    elif x["basis"] != y["basis"]:
        state = "BASIS_DISAGREEMENT"
    elif x["label"] == "REJECT_SOURCE":
        state = "BOTH_REJECT_SOURCE"
    else:
        state = "AGREED"
    source_state = ("INCOMPLETE" if not (x["source"] and y["source"])
                    else "AGREED" if x["source"] == y["source"] else "DISAGREEMENT")
    return dict(case_id=case, task=tab, state=state, source_state=source_state,
                r1_label=x["label"], r2_label=y["label"], r1_basis=x["basis"], r2_basis=y["basis"],
                r1_source=x["source"], r2_source=y["source"],
                r1_missing=";".join(x["missing"]), r2_missing=";".join(y["missing"]),
                final_status="PENDING_HUMAN_REVIEW")

def build_report(names, cases, answers):
    report = {"reviewers": names,
              "note": "Agreement between two reviewers only; not accuracy or benchmark results.",
              "tasks": {}}
    rows = []
    for tab, labels in TABS.items():
        ids = [c for c in cases if cases[c]["task"] == TASK[tab]]
        compared = {c: compare(c, tab, answers[c][1], answers[c][2]) for c in ids}
        rows += compared.values()

        def agreement(subset, field, values):
            pairs = [(compared[c]["r1_" + field], compared[c]["r2_" + field]) for c in subset]
            return stats([p for p in pairs if all(p)], values)

        def grouped(group, field, values):
            return {g: {"records": len(members), **agreement(members, field, values)}
                    for g in sorted({cases[c][group] for c in ids})
                    for members in [[c for c in ids if cases[c][group] == g]]}

        task = {"records": len(ids),
                "labelled_by_both": agreement(ids, "label", labels)["n"],
                "complete": sum(compared[c]["state"] != "INCOMPLETE" for c in ids),
                "incomplete": sum(compared[c]["state"] == "INCOMPLETE" for c in ids),
                "overall": agreement(ids, "label", labels),
                "source_check": {**agreement(ids, "source", SOURCE),
                                 "disagreements": sum(compared[c]["source_state"] == "DISAGREEMENT" for c in ids),
                                 "incomplete": sum(compared[c]["source_state"] == "INCOMPLETE" for c in ids)}}
        for group in ("data_class", "batch", "priority"):
            task["by_" + group] = grouped(group, "label", labels)
            task["source_check"]["by_" + group] = grouped(group, "source", SOURCE)
        if tab == "Contradiction":
            task["basis"] = agreement(ids, "basis", BASIS)
        report["tasks"][tab] = task
    return report, rows

def fill_adjudication(template, destination, rows):
    by_case = {r["case_id"]: r for r in rows}
    wb = load_workbook(template)
    for tab in TABS:
        ws = wb[tab]
        col = {c.value: c.column for c in ws[1]}
        for h in ("state", "source_state", "r1_source", "r2_source"):
            if h not in col:
                col[h] = ws.max_column + 1
                ws.cell(1, col[h], h)
        for i in range(2, ws.max_row + 1):
            row = by_case[ws.cell(i, col["case_id"]).value]
            for h in ("r1_label", "r2_label", "r1_source", "r2_source", "state", "source_state"):
                ws.cell(i, col[h], row[h])
        ws.auto_filter.ref = ws.dimensions
    wb.save(destination)

def run(args):
    cases = {x["case_id"]: x for x in load_csv(args.audit)}
    key = load_csv(args.key)
    answers = {c: {} for c in cases}
    names = []
    for n, path in ((1, args.r1), (2, args.r2)):
        mine = [k for k in key if k["reviewer"] == f"reviewer_{n}"]
        ids = {k["item_id"]: k["case_id"] for k in mine}
        if not (len(mine) == len(ids) == len(set(ids.values())) == len(cases) and set(ids.values()) == set(cases)):
            raise Invalid(f"{args.key}: reviewer_{n} must have each audited case exactly once")
        tab_of = {v: k for k, v in TASK.items()}
        assigned = {i: tab_of[cases[c]["task"]] for i, c in ids.items()}
        issued = Path(args.issued) / f"reviewer_{n}" / f"reviewer_{n}_annotations.xlsx"
        submission = read(path, issued, assigned)
        names.append(submission["name"])
        for iid, values in submission["items"].items():
            answers[ids[iid]][n] = values
    if names[0].casefold() == names[1].casefold():
        raise Invalid("the two submissions name the same reviewer")

    out = Path(args.out)
    filled = out / "adjudication_filled.xlsx"
    if args.fill_adjudication and filled.exists():
        raise Invalid(f"{filled} exists; not overwriting")
    report, rows = build_report(names, cases, answers)
    out.mkdir(parents=True, exist_ok=True)
    (out / "agreement_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    write_csv(out / "case_comparison.csv", list(rows[0]), rows)
    write_csv(out / "source_check_disagreements.csv", ["case_id","task","r1_source","r2_source","final_status"],
              [{k: r[k] for k in ("case_id","task","r1_source","r2_source","final_status")}
               for r in rows if r["source_state"] == "DISAGREEMENT"])
    if args.fill_adjudication:
        fill_adjudication(args.fill_adjudication, filled, rows)
    for tab, t in report["tasks"].items():
        o = t["overall"]
        print(tab, "complete:", t["complete"], "incomplete:", t["incomplete"], "label agreement:", o["percent_agreement"],
              "kappa:", o["cohens_kappa"], "source disagreements:", t["source_check"]["disagreements"])

def main():
    p = argparse.ArgumentParser()
    p.add_argument("r1")
    p.add_argument("r2")
    for f in ("--key", "--audit", "--out"):
        p.add_argument(f, required=True)
    p.add_argument("--issued", default=Path(__file__).resolve().parents[1])
    p.add_argument("--fill-adjudication")
    try:
        run(p.parse_args())
    except Invalid as e:
        sys.exit(f"REJECTED: {e}")

if __name__ == "__main__":
    main()
