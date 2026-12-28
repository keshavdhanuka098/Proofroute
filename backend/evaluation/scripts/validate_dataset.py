"""Validate the datasets and write reports/collection_summary.json.
  python validate_dataset.py [--self-test]     exit code 1 if any structural error"""
import collections, datetime, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
EVL = {"SUPPORTED","PARTIALLY_SUPPORTED","UNSUPPORTED","CONTRADICTED","UNVERIFIABLE"}
CTL = {"Numerical contradiction","Date and timeline contradiction","Entity contradiction","Factual contradiction","Logical contradiction","Contextual disagreement","AGREE"}

def parse(path, errors):
    rows = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        try:
            r = json.loads(line); assert isinstance(r, dict); rows.append(r)
        except Exception: errors.append((f"{path.name}:{n}", "bad_jsonl"))
    return rows

def check(ev, ct, reg, errors, incomplete):
    ids, seen = set(), set()
    today = datetime.date.today()
    for s in reg.values():
        d = s.get("publication_date")
        if not str(s.get("url","")).startswith("https://"): errors.append((s["source_id"], "missing_url"))
        if d is not None:
            try: ok = datetime.date.fromisoformat(d) <= datetime.date.fromisoformat(s["retrieval_date"]) <= max(today, datetime.date(2026,12,27))
            except Exception: ok = False
            if not ok or not s.get("publication_date_evidence"): errors.append((s["source_id"], "unsupported_publication_date"))
    raw = {}
    def refs_ok(cid, side_ids, refs, passage, url):
        for i in side_ids:
            if i not in reg: errors.append((cid, "broken_source_reference"))
        if side_ids and side_ids[0] in reg and url != reg[side_ids[0]]["url"]: errors.append((cid, "broken_source_reference"))
        for i in side_ids:
            if "excerpt" in reg.get(i, {}) and reg[i]["excerpt"] not in passage: errors.append((cid, "passage_not_in_source"))
        for ref in refs:
            f = ROOT/"sources"/"raw"/f"{ref['source_id']}.csv"
            if not f.exists(): incomplete.setdefault(cid, "snapshot_not_downloaded_unverified"); continue
            import pandas as pd
            df = raw.setdefault(ref["source_id"], pd.read_csv(f, low_memory=False))
            m = df
            for k, v in ref["keys"].items(): m = m[m[k] == v]
            if len(m) != 1 or any(str(m.iloc[0][k]) != str(v) and m.iloc[0][k] != v for k, v in ref["fields"].items()): errors.append((cid, "passage_not_in_source"))
    for r in ev + ct:
        c = r.get("case_id", "?")
        if c in ids: errors.append((c, "duplicate_id"))
        ids.add(c)
        is_ev = "claim" in r
        texts = [r.get("claim","")] if is_ev else [r.get("statement_a",""), r.get("statement_b","")]
        key = (is_ev, *[" ".join(re.findall(r"[\w.]+", t.lower())) for t in texts], r.get("claim_source_id") if is_ev else None)
        if key in seen: errors.append((c, "duplicate_record"))
        seen.add(key)
        if r.get("label_status") != "PENDING_HUMAN_REVIEW": errors.append((c, "label_status_not_pending"))
        if any(len(t.split()) < 5 for t in texts) or len(r.get("explanation","").split()) < 3 or not r.get("domain"): errors.append((c, "insufficient_context"))
        if is_ev:
            if r.get("expected_label") not in EVL: errors.append((c, "invalid_label"))
            if r.get("unverifiable_type") == "EVIDENCE_INACCESSIBLE":
                if not r.get("source_url"): errors.append((c, "missing_url"))
                incomplete[c] = "evidence_inaccessible_no_passage"
            else:
                if not r.get("source_url"): errors.append((c, "missing_url"))
                if not r.get("source_passage","").strip(): errors.append((c, "missing_passage"))
                refs_ok(c, r.get("source_ids",[]), r.get("evidence_refs",[]), r.get("source_passage",""), r.get("source_url"))
        else:
            if r.get("expected_classification") not in CTL: errors.append((c, "invalid_label"))
            if not r.get("relevant_context"): errors.append((c, "insufficient_context"))
            for side in ("source_a","source_b"):
                s = r.get(side) or {}
                if not s.get("url"): errors.append((c, "missing_url"))
                if not s.get("passage","").strip(): errors.append((c, "missing_passage"))
                refs_ok(c, s.get("source_ids",[]), s.get("evidence_refs",[]), s.get("passage",""), s.get("url"))

def main():
    errors, incomplete = [], {}
    ev = parse(ROOT/"datasets"/"evidence_cases.jsonl", errors); ct = parse(ROOT/"datasets"/"contradiction_cases.jsonl", errors)
    reg = {s["source_id"]: s for s in json.loads((ROOT/"sources"/"source_registry.json").read_text())}
    check(ev, ct, reg, errors, incomplete)
    if "--self-test" in sys.argv:
        import copy
        def run(mut, want, rmut=None):
            e2, c2, r2, errs = copy.deepcopy(ev[:2]), copy.deepcopy(ct[:1]), copy.deepcopy(reg), []
            mut(e2); rmut and rmut(r2); check(e2, c2, r2, errs, {}); assert want in {x[1] for x in errs}, want
        run(lambda e: e[0].update(source_url=""), "missing_url")
        run(lambda e: e.append(copy.deepcopy(e[0])), "duplicate_record")
        run(lambda e: e[0].update(source_passage=""), "missing_passage")
        run(lambda e: e[0].update(expected_label="TRUE"), "invalid_label")
        run(lambda e: e[0].update(source_ids=["NOPE"]), "broken_source_reference")
        run(lambda e: e[0].update(claim="too short"), "insufficient_context")
        run(lambda e: e[0]["evidence_refs"][0]["fields"].update(Value=1), "passage_not_in_source")
        run(lambda e: None, "unsupported_publication_date", lambda r: next(iter(r.values())).update(publication_date="2026-01-01", publication_date_evidence=None))
        bad = []; tmp = ROOT/"reports"/".bad.jsonl"; tmp.write_text("{not json\n"); parse(tmp, bad); tmp.unlink(); assert bad
        print("self-test: all 9 detectors fired")
    allr = ev + ct
    flagged = set(incomplete) | {e[0] for e in errors}
    count = lambda rows, k: dict(sorted(collections.Counter(r[k] for r in rows).items()))
    origin = count(allr, "case_origin")
    summary = {
        "generated": datetime.date.today().isoformat(),
        "total_records": len(allr), "evidence_records": len(ev), "contradiction_records": len(ct),
        "real_sourced_records": origin.get("real_sourced_claim",0) + origin.get("real_sourced_pair",0),
        "derived_examples": origin.get("derived",0),
        "synthetically_altered_contradiction_cases": sum(r["synthetically_altered"] for r in ct),
        "awaiting_human_review": sum(r["label_status"] == "PENDING_HUMAN_REVIEW" for r in allr),
        "human_verified_ground_truth": 0,
        "incomplete_records": len(incomplete), "incomplete_reasons": dict(collections.Counter(incomplete.values())),
        "structurally_complete_candidates": len(allr) - len(flagged),
        "unique_source_documents": len({s["url"] for s in reg.values()}),
        "source_documents_by_type": dict(collections.Counter(s["source_type"] for s in reg.values())),
        "domain": {"evidence": count(ev,"domain"), "contradiction": count(ct,"domain")},
        "proposed_label": {"evidence": count(ev,"expected_label"), "contradiction": count(ct,"expected_classification")},
        "unverifiable_types": dict(collections.Counter(r["unverifiable_type"] for r in ev if r["unverifiable_type"])),
        "validation_errors": [{"record": a, "error": b} for a, b in errors]}
    (ROOT/"reports"/"collection_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    return 1 if errors else 0
if __name__ == "__main__": sys.exit(main())
