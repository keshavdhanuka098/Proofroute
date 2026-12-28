"""Export pending-review CSVs. Refuses to overwrite a sheet that already has human input unless --force."""
import csv, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
HUMAN = ["human_label","reviewer","review_date","reviewer_notes"]
def export(src, dst, row):
    out = ROOT/"annotations"/dst
    if out.exists() and "--force" not in sys.argv and any(r.get("human_label") for r in csv.DictReader(out.open(encoding="utf-8-sig"))):
        sys.exit(f"{dst} contains human labels; not overwriting.")
    rows = [row(json.loads(l)) for l in (ROOT/"datasets"/src).read_text().splitlines()]
    safe = lambda v: "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) + HUMAN); w.writeheader()
        w.writerows([{k: safe(v) for k, v in r.items()} for r in rows])
    print(dst, len(rows))
base = lambda r: {"case_id": r["case_id"], "label_status": "PENDING_HUMAN_REVIEW", "case_origin": r["case_origin"]}
reason = lambda r: r["uncertainty_note"] or "Label proposed by AI; not independently checked."
export("evidence_cases.jsonl", "pending_evidence_labels.csv", lambda r: base(r) | {"claim": r["claim"], "source_url": r["source_url"],
    "suggested_label": r["expected_label"], "evidence": r["source_passage"] or r["explanation"], "explanation": r["explanation"], "reason_for_uncertainty": reason(r)})
export("contradiction_cases.jsonl", "pending_contradiction_labels.csv", lambda r: base(r) | {"statement_a": r["statement_a"], "statement_b": r["statement_b"],
    "url_a": r["source_a"]["url"], "url_b": r["source_b"]["url"], "suggested_label": r["expected_classification"],
    "evidence": f"A: {r['source_a']['passage']} | B: {r['source_b']['passage']}", "explanation": r["explanation"], "context": r["relevant_context"], "reason_for_uncertainty": reason(r)})
