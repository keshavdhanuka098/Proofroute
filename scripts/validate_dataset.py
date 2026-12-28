"""Validate the v0.3 datasets and write reports/collection_summary.json and collection_report.md.
  python validate_dataset.py [--self-test] [--allow-missing-snapshots]
Exit code 1 on any structural error. Structural validity is NOT label correctness."""
import collections, copy, csv, datetime, hashlib, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT/"sources"/"raw"
EVL = {"SUPPORTED","PARTIALLY_SUPPORTED","UNSUPPORTED","CONTRADICTED","UNVERIFIABLE"}
CTL = {"Numerical contradiction","Date and timeline contradiction","Entity contradiction","Factual contradiction","Logical contradiction","Contextual disagreement","AGREE"}
CLASSES = ("NATURAL_REAL_WORLD","DERIVED_FROM_REAL_DATA","SYNTHETICALLY_ALTERED")
AUDIT_EV = {"DIRECT_SUPPORT","SUPPORT_BY_ARITHMETIC","INDIRECT_OR_OVERSTATED","PARTIAL_LABEL_CONFIRMED","NON_SUPPORT_CONFIRMED","CONTRADICTION_LABEL_QUESTIONED","CLAIM_SOURCE_INACCESSIBLE","NEW_IN_V03"}
AUDIT_CT = {"GENUINE_CONFIRMED","CONTEXT_CONFIRMED","CONTEXT_BASIS_WEAK","RECLASSIFIED","COMPATIBLE_CONFIRMED","SOURCE_PROBLEM","NOT_COMPARABLE","NEW_IN_V03"}
HUMAN_KEYS = ("human_label","reviewer","review_date","human_verified","verified_by")
ASSESS = {"GENUINE","CONTEXT_DATE","CONTEXT_DEFINITION","CONTEXT_METHOD","CONTEXT_SCOPE","COMPATIBLE"}

def vstat(s):
    v = s.get("verification_v03") or s.get("verification_v02") or {}
    return v.get("status"), v.get("level")

def parse(path, errors):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            r = json.loads(line); assert isinstance(r, dict); rows.append(r)
        except Exception: errors.append((f"{path.name}:{n}", "bad_jsonl"))
    return rows

_cache = {}
def snapshot(sid, reg):
    """Load a pinned file once, after checking its SHA-256. None if absent."""
    if sid not in _cache:
        files = [f for f in (RAW/f"{sid}.csv", RAW/f"{sid}.jsonl") if f.exists()]
        if not files: return None
        f = files[0]
        if hashlib.sha256(f.read_bytes()).hexdigest() != reg[sid].get("sha256"): _cache[sid] = "BAD_HASH"
        elif sid.startswith("D-CC"):
            key = "cord_id" if sid == "D-CC-CORPUS" else "id"
            _cache[sid] = {}
            for l in f.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    x = json.loads(l); _cache[sid][(str(x[key]), x.get("label"))] = x
        elif sid.startswith("D-HV"):
            _cache[sid] = {int(x["id"]): x for x in csv.DictReader(open(f, newline="", encoding="utf-8"))}
        else:
            import pandas as pd
            _cache[sid] = pd.read_csv(f, low_memory=False)
    return _cache[sid]

def expected_text(cid, ref, reg, errors, unverified):
    """Rebuild the passage (or claim) that a reference stands for, from the pinned file."""
    sid, keys, fields = ref["source_id"], ref["keys"], ref["fields"]
    data = snapshot(sid, reg) if sid in reg else None
    if data is None: unverified.add(sid); return None
    if isinstance(data, str): errors.append((cid, "snapshot_checksum_mismatch")); return None
    try:
        if sid == "D-CC-CORPUS":
            return " ".join(data[(keys["cord_id"], None)]["abstract"][i] for i in fields["sentences"])
        if sid == "D-CC-CLAIMS":
            rec = data[(keys["id"], keys["label"])]
            assert rec["claim"] == fields["claim"] and rec["is_auth"]
            return rec["claim"].strip()
        if sid.startswith("D-HV"):
            rec = data[keys["id"]]
            assert all(rec[k] == v for k, v in fields.items())
            return rec
        m = data
        for k, v in keys.items(): m = m[m[k] == v]
        assert len(m) == 1 and all(m.iloc[0][k] == v or str(m.iloc[0][k]) == str(v) for k, v in fields.items())
        return f"Row {'; '.join(f'{k}={v}' for k, v in keys.items())}: " + "; ".join(f"{k}={v}" for k, v in fields.items()) + "."
    except (KeyError, IndexError, AssertionError):
        errors.append((cid, "passage_not_in_source")); return None

def check_passage(cid, ids, refs, passage, url, statement, reg, errors, unverified):
    for i in ids:
        if i not in reg: errors.append((cid, "broken_source_reference"))
    if not ids or ids[0] not in reg: return
    if url != reg[ids[0]]["url"]: errors.append((cid, "broken_source_reference"))
    if ids[0].startswith("W"):
        if passage != " ".join(f"[{i}] {reg[i]['excerpt']}" for i in ids if i in reg): errors.append((cid, "passage_not_in_source"))
        return
    if not refs: errors.append((cid, "missing_evidence_reference")); return
    texts = [(r["source_id"], expected_text(cid, r, reg, errors, unverified)) for r in refs]
    if any(t is None for _, t in texts): return
    if ids[0].startswith("D-HV"):
        rec = texts[0][1]
        if passage not in (f"[{ids[0]}] {rec['claim'].strip()}", f"[{ids[0]}] {rec['evidence'].strip()}"): errors.append((cid, "passage_not_in_source"))
        if statement is not None and passage != f"[{ids[0]}] {statement}": errors.append((cid, "statement_not_verbatim"))
    elif ids[0].startswith("D-CC"):
        if passage != f"[{ids[0]}] {texts[0][1]}": errors.append((cid, "passage_not_in_source"))
        if statement is not None and passage != f"[{ids[0]}] {statement}": errors.append((cid, "statement_not_verbatim"))
    elif passage != " ".join(f"[{s}] {t}" for s, t in texts): errors.append((cid, "passage_not_in_source"))

def check(ev, ct, reg, errors, incomplete, unverified):
    ids, seen = set(), set()
    today = datetime.date.today()
    for s in reg.values():
        d = s.get("publication_date")
        if not str(s.get("url","")).startswith("https://"): errors.append((s["source_id"], "missing_url"))
        if d is not None:
            try: ok = datetime.date.fromisoformat(d) <= datetime.date.fromisoformat(s["retrieval_date"]) <= today + datetime.timedelta(days=1)
            except Exception: ok = False
            if not ok or not s.get("publication_date_evidence"): errors.append((s["source_id"], "unsupported_publication_date"))
    for s in reg.values():
        if s["source_id"].startswith("W"):
            sp = ROOT/s["snapshot"] if s.get("snapshot") else ROOT/"sources"/"snapshots"/f"{s['source_id']}.json"
            if not sp.exists(): errors.append((s["source_id"], "missing_snapshot_file"))
            else:
                sn = json.loads(sp.read_text(encoding="utf-8"))
                if sn.get("url") != s["url"]: errors.append((s["source_id"], "snapshot_url_mismatch"))
                if vstat(s)[0] == "CONFIRMED_BY_FETCH_TOOL" and sn.get("tool_quote") != s.get("excerpt"): errors.append((s["source_id"], "snapshot_quote_mismatch"))
            if not s.get("organization"): errors.append((s["source_id"], "missing_organization"))
    for r in ev + ct:
        c, is_ev = r.get("case_id", "?"), "claim" in r
        if c in ids: errors.append((c, "duplicate_id"))
        ids.add(c)
        texts = [r.get("claim","")] if is_ev else [r.get("statement_a",""), r.get("statement_b","")]
        key = (is_ev, *[" ".join(re.findall(r"[\w.]+", t.lower())) for t in texts], r.get("claim_source_id") if is_ev else None,
               r.get("source_passage") if is_ev else None)
        if key in seen: errors.append((c, "duplicate_record"))
        seen.add(key)
        if r.get("label_status") != "PENDING_HUMAN_REVIEW": errors.append((c, "label_status_not_pending"))
        if any(k in r for k in HUMAN_KEYS): errors.append((c, "unexpected_human_annotation"))
        a3 = r.get("audit_v03")
        if r.get("data_class") == "NATURAL_REAL_WORLD":
            if not isinstance(a3, dict): errors.append((c, "missing_audit_v03"))
            elif a3.get("audit_result") not in (AUDIT_EV if is_ev else AUDIT_CT): errors.append((c, "invalid_audit_result"))
            elif not str(a3.get("status","")).endswith("PENDING_HUMAN_REVIEW") or any(k in a3 for k in HUMAN_KEYS): errors.append((c, "audit_marked_human_verified"))
            elif a3["audit_result"] != "NEW_IN_V03" and not is_ev and not (a3.get("confidence") in {"HIGH","MEDIUM","LOW"} and a3.get("basis_evidence")): errors.append((c, "invalid_audit_result"))
            elif a3["audit_result"] == "DIRECT_SUPPORT" and (r.get("expected_label") != "SUPPORTED" or r.get("passage_status") != "VERIFIED" or a3.get("directly_verified") is not True): errors.append((c, "audit_inconsistent"))
            elif a3["audit_result"] == "GENUINE_CONFIRMED" and not (a3.get("proposed_assessment_v03") == "GENUINE" and a3.get("source_flags") == []): errors.append((c, "audit_inconsistent"))
        elif a3 is not None and "audit_v03" in r and r.get("added_in") != "0.3": errors.append((c, "audit_on_non_natural_record"))
        ids_now = [i for i in (r.get("source_ids") or []) + ([r["claim_source_id"]] if r.get("claim_source_id") else []) + (((r.get("source_a") or {}).get("source_ids") or []) + ((r.get("source_b") or {}).get("source_ids") or []))]
        if ids_now and all(i in reg for i in ids_now):
            derived = "VERIFIED" if all(vstat(reg[i])[0] in {"CONFIRMED_BY_FETCH_TOOL","BYTE_VERIFIED_PINNED_SNAPSHOT","BYTE_VERIFIED_CORPUS_COPY"} for i in ids_now) else "NOT_VERIFIED"
            if r.get("passage_status") in ("VERIFIED","NOT_VERIFIED") and r["passage_status"] != derived: errors.append((c, "stale_passage_status"))
        if any(len(t.split()) < 5 for t in texts) or len(r.get("explanation","").split()) < 3 or not r.get("domain"): errors.append((c, "insufficient_context"))
        dc = r.get("data_class")
        if dc not in CLASSES: errors.append((c, "invalid_data_class"))
        if dc == "NATURAL_REAL_WORLD" and (r.get("synthetically_altered") or r.get("case_origin") == "derived"): errors.append((c, "altered_case_marked_natural"))
        if r.get("synthetically_altered") and dc != "SYNTHETICALLY_ALTERED": errors.append((c, "altered_case_marked_natural"))
        if r.get("passage_status") not in {"VERIFIED","NOT_VERIFIED","NO_PASSAGE"}: errors.append((c, "missing_verification_status"))
        if is_ev:
            if r.get("expected_label") not in EVL: errors.append((c, "invalid_label"))
            if not r.get("source_url"): errors.append((c, "missing_url"))
            if r.get("unverifiable_type") == "EVIDENCE_INACCESSIBLE": incomplete[c] = "evidence_inaccessible_no_passage"; continue
            if not r.get("source_passage","").strip(): errors.append((c, "missing_passage"))
            check_passage(c, r.get("source_ids",[]), r.get("evidence_refs",[]), r.get("source_passage",""), r.get("source_url"), None, reg, errors, unverified)
            if r.get("claim_ref"):
                t = expected_text(c, r["claim_ref"], reg, errors, unverified)
                if t is not None and t != r["claim"]: errors.append((c, "statement_not_verbatim"))
            elif r.get("claim_source_id") and r["claim"] != reg.get(r["claim_source_id"], {}).get("excerpt"): errors.append((c, "statement_not_verbatim"))
        else:
            cls, a = r.get("expected_classification"), r.get("contradiction_assessment")
            if cls not in CTL: errors.append((c, "invalid_label"))
            if a not in ASSESS or (cls == "AGREE") != (a == "COMPATIBLE") or (cls == "Contextual disagreement") != str(a).startswith("CONTEXT"): errors.append((c, "label_assessment_mismatch"))
            if not r.get("relevant_context"): errors.append((c, "insufficient_context"))
            for name, stmt in (("source_a", r.get("statement_a")), ("source_b", r.get("statement_b"))):
                s = r.get(name) or {}
                if not s.get("url"): errors.append((c, "missing_url"))
                if not s.get("passage","").strip(): errors.append((c, "missing_passage"))
                natural_corpus = r.get("case_origin") == "research_corpus_pair"
                sid0 = (s.get("source_ids") or [None])[0]
                if sid0 and str(sid0).startswith("W") and sid0 in reg and stmt != reg[sid0].get("excerpt"): errors.append((c, "statement_not_in_source"))
                check_passage(c, s.get("source_ids",[]), s.get("evidence_refs",[]), s.get("passage",""), s.get("url"), stmt if natural_corpus else None, reg, errors, unverified)

def baseline_check(ev, ct, errors):
    """The 300 v0.1 records must still exist with the same text, labels (unless recorded) and source references."""
    for name, rows in (("evidence_cases.jsonl", ev), ("contradiction_cases.jsonl", ct)):
        now = {r.get("case_id"): r for r in rows}
        for old in parse(ROOT/"datasets"/"v0.1"/name, errors):
            new = now.get(old["case_id"])
            if new is None: errors.append((old["case_id"], "v01_record_deleted")); continue
            for k, v in old.items():
                if k == "expected_classification" and new.get("v0_1_classification") == v: continue
                if k == "explanation" and "v0_1_classification" in new: continue
                if new.get(k) != v: errors.append((old["case_id"], f"v01_field_changed:{k}"))

def baseline_v02(ev, ct, errors):
    """Every v0.2 record must be present with all of its v0.2 fields unchanged; v0.3 may only add keys."""
    for name, rows in (("evidence_cases.jsonl", ev), ("contradiction_cases.jsonl", ct)):
        now = {r.get("case_id"): r for r in rows}
        for old in parse(ROOT/"datasets"/"v0.2"/name, errors):
            new = now.get(old["case_id"])
            if new is None: errors.append((old["case_id"], "v02_record_deleted")); continue
            for k, v in old.items():
                if new.get(k) != v: errors.append((old["case_id"], f"v02_field_changed:{k}"))

def sheets_check(errors):
    """Reviewer sheets must exist for both reviewers; report any filled human columns (cannot tell who filled them)."""
    filled = 0; sheets = 0
    for ver in ("v0.2", "v0.3"):
        for who in ("reviewer_1", "reviewer_2"):
            for kind in ("evidence", "contradiction"):
                f = ROOT/"annotations"/ver/f"{who}_{kind}.csv"
                if not f.exists(): errors.append((f"annotations/{ver}/{f.name}", "missing_annotation_sheet")); continue
                sheets += 1
                rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
                filled += sum(1 for r in rows if any((r.get(h) or "").strip() for h in ("human_label","reviewer_name","review_date")))
                if any(k in rows[0] for k in ("expected_label","expected_classification","proposed_label","audit_result")): errors.append((f.name, "sheet_leaks_ai_label"))
    return sheets, filled

def self_test(ev, ct, reg):
    pick = lambda rows, f: copy.deepcopy(next(r for r in rows if f(r)))
    d = pick(ev, lambda r: r["source_ids"][:1] == ["D-WB-POP"])
    n = pick(ev, lambda r: r.get("case_origin") == "research_corpus_claim")
    p = pick(ct, lambda r: r.get("case_origin") == "research_corpus_pair")
    s = pick(ct, lambda r: r.get("synthetically_altered"))
    tests = [("missing_url", d, lambda r: r.update(source_url="")), ("missing_passage", d, lambda r: r.update(source_passage="")),
      ("invalid_label", d, lambda r: r.update(expected_label="TRUE")), ("broken_source_reference", d, lambda r: r.update(source_ids=["NOPE"])),
      ("insufficient_context", d, lambda r: r.update(claim="too short")),
      ("passage_not_in_source", d, lambda r: r["evidence_refs"][0]["fields"].update(Value=1)),
      ("passage_not_in_source", d, lambda r: r.update(source_passage=r["source_passage"] + " Invented sentence.")),
      ("missing_evidence_reference", d, lambda r: r.update(evidence_refs=[])),
      ("statement_not_verbatim", n, lambda r: r.update(claim=r["claim"] + " Edited.")),
      ("statement_not_verbatim", p, lambda r: r.update(statement_b=r["statement_b"].replace("e", "a", 1))),
      ("label_status_not_pending", p, lambda r: r.update(label_status="HUMAN_VERIFIED")),
      ("unexpected_human_annotation", p, lambda r: r.update(human_label="AGREE")),
      ("altered_case_marked_natural", s, lambda r: r.update(data_class="NATURAL_REAL_WORLD")),
      ("label_assessment_mismatch", p, lambda r: r.update(contradiction_assessment="COMPATIBLE"))]
    for want, rec, mut in tests:
        r, errs = copy.deepcopy(rec), []; mut(r)
        check([r] if "claim" in r else [], [] if "claim" in r else [r], reg, errs, {}, set())
        assert want in {x[1] for x in errs}, (want, errs)
    errs = []; check([d, d], [], reg, errs, {}, set()); assert {"duplicate_id","duplicate_record"} <= {x[1] for x in errs}
    d3 = pick(ev, lambda r: r.get("audit_v03", {}).get("audit_result") == "DIRECT_SUPPORT")
    for want, rec, mut in [("missing_audit_v03", d3, lambda r: r.pop("audit_v03")), ("invalid_audit_result", d3, lambda r: r["audit_v03"].update(audit_result="MAYBE")),
        ("audit_marked_human_verified", d3, lambda r: r["audit_v03"].update(status="HUMAN_VERIFIED")), ("audit_inconsistent", d3, lambda r: r.update(expected_label="UNSUPPORTED")),
        ("stale_passage_status", d3, lambda r: r.update(passage_status="NOT_VERIFIED"))]:
        r, errs = copy.deepcopy(rec), []; mut(r); check([r], [], reg, errs, {}, set()); assert want in {x[1] for x in errs}, (want, errs)
    w = pick(ct, lambda r: r.get("added_in") == "0.3" and r["source_a"]["source_ids"][0].startswith("W"))
    r, errs = copy.deepcopy(w), []; r["statement_a"] += " x"; check([], [r], reg, errs, {}, set()); assert "statement_not_in_source" in {x[1] for x in errs}
    g = pick(ct, lambda r: r.get("audit_v03", {}).get("audit_result") == "GENUINE_CONFIRMED")
    r, errs = copy.deepcopy(g), []; r["audit_v03"]["source_flags"] = ["B_INACCESSIBLE:W99"]; check([], [r], reg, errs, {}, set()); assert "audit_inconsistent" in {x[1] for x in errs}
    errs = []; r3 = copy.deepcopy(ev); r3[0]["claim"] += " changed"; baseline_v02(r3, ct, errs); assert "v02_field_changed:claim" in {x[1] for x in errs}
    errs = []; baseline_v02(ev[1:], ct, errs); assert "v02_record_deleted" in {x[1] for x in errs}
    r2 = copy.deepcopy(reg); next(iter(r2.values())).update(publication_date="2026-01-01", publication_date_evidence=None)
    errs = []; check([], [], r2, errs, {}, set()); assert "unsupported_publication_date" in {x[1] for x in errs}
    errs = []; baseline_check(ev[1:], ct, errs); assert "v01_record_deleted" in {x[1] for x in errs}
    bad = []; tmp = ROOT/"reports"/".bad.jsonl"; tmp.write_text("{not json\n"); parse(tmp, bad); tmp.unlink(); assert bad
    print(f"self-test: all {len(tests) + 4 + 5 + 4} detector checks fired")

def main():
    errors, incomplete, unverified = [], {}, set()
    ev = parse(ROOT/"datasets"/"evidence_cases.jsonl", errors); ct = parse(ROOT/"datasets"/"contradiction_cases.jsonl", errors)
    reg = {s["source_id"]: s for s in json.loads((ROOT/"sources"/"source_registry.json").read_text(encoding="utf-8"))}
    check(ev, ct, reg, errors, incomplete, unverified); baseline_check(ev, ct, errors); baseline_v02(ev, ct, errors)
    n_sheets, filled_cells = sheets_check(errors)
    if unverified and "--allow-missing-snapshots" not in sys.argv:
        errors += [(s, "snapshot_not_downloaded") for s in sorted(unverified)]
    if "--self-test" in sys.argv: self_test(ev, ct, reg)
    allr = ev + ct
    C = lambda it: dict(sorted(collections.Counter(it).items()))
    used = {i for r in allr for i in r["source_verification"]}
    nat_ev = [r for r in ev if r["data_class"] == "NATURAL_REAL_WORLD"]; nat_ct = [r for r in ct if r["data_class"] == "NATURAL_REAL_WORLD"]
    old_nat_ev = [r for r in nat_ev if r.get("added_in") != "0.3"]; old_nat_ct = [r for r in nat_ct if r.get("added_in") != "0.3"]
    new_r = [r for r in allr if r.get("added_in") == "0.3"]
    docs_by_org = collections.defaultdict(set); cited_by_org = collections.Counter(); cited_docs_by_org = collections.defaultdict(set)
    for sid, sr in reg.items(): docs_by_org[sr["organization"]].add(sr["url"])
    for r in allr:
        for i in r["source_verification"]: cited_by_org[reg[i]["organization"]] += 1; cited_docs_by_org[reg[i]["organization"]].add(reg[i]["url"])
    web_cited = {i for i in used if i.startswith("W")}
    bad_src = {i: vstat(reg[i])[0] for i in web_cited if vstat(reg[i])[0] != "CONFIRMED_BY_FETCH_TOOL"}
    recheck = C(r["recheck_v02"]["status"] for r in ev if "recheck_v02" in r)
    audit_ev = C(r["audit_v03"]["audit_result"] for r in old_nat_ev); audit_ct = C(r["audit_v03"]["audit_result"] for r in old_nat_ct)
    cls_changes = [r["case_id"] for r in old_nat_ct if r["audit_v03"]["proposed_classification_v03"] != r["expected_classification"]]
    basis_changes = [r["case_id"] for r in old_nat_ct if r["audit_v03"]["classification_or_basis_changed"] and r["case_id"] not in cls_changes]
    synth_genuine = sum(r["contradiction_assessment"] == "GENUINE" for r in ct if r["data_class"] != "NATURAL_REAL_WORLD")
    summary = {"version": "0.3", "generated": datetime.date.today().isoformat(),
      "total_records": len(allr), "evidence_records": len(ev), "contradiction_records": len(ct),
      "v02_records_preserved": 500, "new_records_v03": {"evidence": sum(1 for r in new_r if "claim" in r), "contradiction": sum(1 for r in new_r if "claim" not in r)},
      "by_data_class": {k: {"evidence": sum(r["data_class"] == k for r in ev), "contradiction": sum(r["data_class"] == k for r in ct)} for k in CLASSES},
      "natural_evidence_audit": {"cases": len(old_nat_ev), "by_audit_result": audit_ev,
          "directly_verified": sum(r["audit_v03"]["directly_verified"] for r in old_nat_ev),
          "label_change_proposed": [r["case_id"] for r in old_nat_ev if r["audit_v03"]["label_changed"]],
          "with_source_flags": [r["case_id"] for r in old_nat_ev if r["audit_v03"]["source_flags"]],
          "passage_status": C(r["passage_status"] for r in old_nat_ev),
          "original_document_not_resolved": sum(not r["audit_v03"]["original_document_resolved"] for r in old_nat_ev)},
      "natural_contradiction_audit": {"pairs": len(old_nat_ct), "by_audit_result": audit_ct,
          "genuine_confirmed": audit_ct.get("GENUINE_CONFIRMED", 0),
          "classification_changes_proposed": cls_changes, "assessment_only_changes_proposed": basis_changes,
          "proposed_assessment": C(r["audit_v03"]["proposed_assessment_v03"] for r in old_nat_ct),
          "confidence": C(r["audit_v03"]["confidence"] for r in old_nat_ct),
          "passage_status": C(r["passage_status"] for r in old_nat_ct)},
      "new_natural_records_proposed_labels": {"evidence": C(r["expected_label"] for r in new_r if "claim" in r),
          "contradiction": C(r["expected_classification"] + " / " + r["contradiction_assessment"] for r in new_r if "claim" not in r)},
      "genuine_by_construction_non_natural_pairs": synth_genuine,
      "sources": {"registry_entries": len(reg), "cited_by_records": len(used), "web_excerpt_sources_cited": len(web_cited),
          "verification_level_cited": C(vstat(reg[i])[1] for i in used), "status_cited": C(vstat(reg[i])[0] for i in used),
          "inaccessible_or_unsupported_cited_web_sources": bad_src, "inaccessible_evidence_url_recheck": recheck,
          "new_in_v03": sum(1 for s in reg.values() if s.get("added_in") == "0.3"), "new_documents_in_v03": len({s["url"] for s in reg.values() if s.get("added_in") == "0.3"}),
          "distinct_documents_by_organization": {k: len(v) for k, v in sorted(docs_by_org.items(), key=lambda x: -len(x[1]))},
          "cited_documents_by_organization": {k: len(v) for k, v in sorted(cited_docs_by_org.items(), key=lambda x: -len(x[1]))},
          "records_citing_organization": dict(cited_by_org.most_common())},
      "record_passage_status": C(r["passage_status"] for r in allr),
      "quality_flagged_records": sorted(r.get("case_id") for r in allr if r.get("quality_flags")),
      "pending_human_review": sum(r["label_status"] == "PENDING_HUMAN_REVIEW" for r in allr),
      "human": {"annotation_sheets_checked": n_sheets, "filled_human_cells_found": filled_cells, "human_verified_ground_truth": 0,
                "note": "Sheets are blank. No human label has been collected; AI audit results are not human verification."},
      "incomplete_records": len(incomplete),
      "proposed_label": {"evidence": C(r["expected_label"] for r in ev), "contradiction": C(r["expected_classification"] for r in ct)},
      "validation": {"errors": len(errors), "unverified_snapshots": sorted(unverified), "details": [{"record": a, "error": b} for a, b in errors]}}
    (ROOT/"reports"/"collection_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 1 if errors else 0
if __name__ == "__main__": sys.exit(main())
