"""Blind annotation sheets for two independent reviewers. Never overwrites a sheet that has any human input."""
import csv, json, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
V03 = "--version" in sys.argv and sys.argv[sys.argv.index("--version") + 1] == "0.3"
OUT = ROOT/"annotations"/("v0.3" if V03 else "v0.2"); OUT.mkdir(parents=True, exist_ok=True)
rd = lambda n: [json.loads(l) for l in open(ROOT/"datasets"/n, encoding="utf-8")]
HUMAN = ["human_label", "source_opened_yes_no", "reviewer_name", "review_date", "reviewer_notes"]
safe = lambda v: "'" + v if v[:1] in ("=", "+", "-", "@") else v
def urls(meta): return " ; ".join(dict.fromkeys(m["url"] for m in meta))
def titles(meta): return " ; ".join(dict.fromkeys(f"{m.get('paper_title') or m['title']}" for m in meta))
ev, ct = rd("evidence_cases.jsonl"), rd("contradiction_cases.jsonl")
sel = (lambda r: r.get("added_in") == "0.3") if V03 else (lambda r: "added_in" not in r)
ev, ct = [r for r in ev if sel(r)], [r for r in ct if sel(r)]
TAG = "V3-" if V03 else ""
key = []
for who, seed in (("reviewer_1", 101), ("reviewer_2", 202)):
    for kind, rows, prefix in (("evidence", ev, "E"), ("contradiction", ct, "C")):
        path = OUT/f"{who}_{kind}.csv"
        if path.exists() and any(r.get(h) for r in csv.DictReader(open(path, encoding="utf-8-sig")) for h in HUMAN + ["contradiction_basis"]):
            sys.exit(f"{path.name} contains human input; not overwriting anything further.")
        order = list(rows); random.Random(f"{seed}{kind}").shuffle(order)
        out = []
        for n, r in enumerate(order, 1):
            item = f"{TAG}R{who[-1]}-{prefix}{n:03d}"
            key.append([item, who, r["case_id"]])
            if kind == "evidence":
                row = {"item_id": item, "claim": r["claim"], "passage": r["source_passage"] or "(no passage retrieved; try the URL)",
                       "source_title": titles(r["source_metadata"]), "source_url": r["source_url"]}
            else:
                a, b = r["source_a"], r["source_b"]
                row = {"item_id": item, "statement_a": r["statement_a"], "statement_b": r["statement_b"],
                       "passage_a": a["passage"], "passage_b": b["passage"], "title_a": titles(a["metadata"]), "title_b": titles(b["metadata"]),
                       "url_a": a["url"], "url_b": b["url"]}
            row = {k: safe(v) for k, v in row.items()}
            if kind == "contradiction": row["contradiction_basis"] = ""
            out.append({**row, **{h: "" for h in HUMAN}})
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
with open(OUT/"ITEM_KEY_coordinator_only.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["item_id", "reviewer", "case_id"]); w.writerows(key)
print("wrote", OUT)
