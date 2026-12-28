"""v0.2 -> v0.3. Additive only: every v0.2 record is copied unchanged and given an `audit_v03` block (natural records);
new records get fresh IDs. Starts from datasets/v0.2/, so it is safe to re-run. AI-proposed labels stay PENDING_HUMAN_REVIEW."""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import audit_v03_decisions as D
SRC, DS = ROOT/"sources", ROOT/"datasets"
TODAY = "2026-12-27"   # date the fetch-tool quotes were collected
rd = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
EV, CT = rd(DS/"v0.2"/"evidence_cases.jsonl"), rd(DS/"v0.2"/"contradiction_cases.jsonl")
REG = {s["source_id"]: s for s in json.load(open(SRC/"source_registry_v0.2.json", encoding="utf-8"))}
WEBV = json.load(open(SRC/"web_verification.json", encoding="utf-8"))

def organization(s):
    fixed = {"D-NOAA-CO2": "NOAA (data mirror)", "D-TEMP": "Global temperature series (data mirror)"}
    if s["source_id"] in fixed: return fixed[s["source_id"]]
    if s["publisher"].startswith("News outlet quoting viral"): return "News outlet (reported viral claim)"
    if s["publisher"].startswith("News outlet quoting PIB"): return "PIB Fact Check (via news outlet)"
    t = (s["publisher"] + " " + s["title"]).lower()
    for k, v in (("reserve bank", "RBI"), ("rbi", "RBI"), ("world bank", "World Bank"), ("datahub", "World Bank (data mirror)"),
                 ("our world in data", "Our World in Data"), ("meteorological", "WMO"), ("who", "WHO"), ("un news", "United Nations"),
                 ("news on air", "Government of India (News On AIR)"), ("mospi", "MoSPI"), ("ministry of finance", "Ministry of Finance (India)"),
                 ("bls", "BLS"), ("cdc", "CDC"), ("posuer", "Check-COVID corpus"), ("sarrouti", "HealthVer corpus"), ("lancet", "The Lancet")):
        if re.search(r"\b" + re.escape(k) + r"\b", t.replace("hifa", "")): return v
    return s["publisher"]
ORG_CLASS = {"RBI", "World Bank", "WHO", "WMO", "United Nations", "Government of India (News On AIR)", "MoSPI", "Ministry of Finance (India)", "BLS", "CDC"}

FR = {}
for n in ("rbi", "wb", "who", "gov", "nc"):
    for i, r in enumerate(json.load(open(SRC/"v0.3_fetch_records"/f"new_{n}.json", encoding="utf-8"))["records"]):
        FR[r["source_key"] if n == "nc" else f"{n[:2]}{i:02d}"] = r
used = sorted({k for t in D.NEW_EV for k in t[:2]} | {k for t in D.NEW_CT for k in t[:2]})
n0 = max(int(k[1:]) for k in REG if k.startswith("W") and k[1:].isdigit())
WID = {k: f"W{n0 + 1 + i}" for i, k in enumerate(used)}
MONTH = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
def iso(txt):
    m = re.match(r"\s*(?:([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})|(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})|(\d{2})/(\d{2})/(\d{4}))", txt)
    if not m: return None
    g = m.groups()
    try:
        if g[0]:
            mo = next(v for k, v in MONTH.items() if k.lower().startswith(g[0].lower()[:3])); return f"{int(g[2]):04d}-{mo:02d}-{int(g[1]):02d}"
        if g[3]:
            mo = next(v for k, v in MONTH.items() if k.lower().startswith(g[4].lower()[:3])); return f"{int(g[5]):04d}-{mo:02d}-{int(g[3]):02d}"
        return f"{g[8]}-{g[6]}-{g[7]}"
    except StopIteration: return None
def retr(note):
    m = re.search(r"retrieved_at[^0-9]*(\d{4}-\d{2}-\d{2})", note or ""); return m.group(1) if m else None
for k in used:
    r = FR[k]; d = iso(r["page_date"]); sid = WID[k]
    REG[sid] = {"source_id": sid, "title": r["title"], "publisher": r.get("publisher") or r["org"],
        "url": r["url"], "publication_date": d, "publication_date_evidence": ("date shown on page: " + r["page_date"]) if d else None,
        "publication_date_text": r["page_date"], "domain": r.get("domain") or ("health" if r["org"] in ("WHO", "CDC") else "economy"),
        "source_type": "primary", "document_id": r["url"], "excerpt": r["excerpt"], "retrieval_date": TODAY,
        "capture_method": "fetch_tool_quote", "relevant_passage": r["excerpt"], "metric": r["metric"], "value": r["value"],
        "added_in": "0.3", "snapshot": f"sources/snapshots/{sid}.json",
        "verification_v03": {"status": "CONFIRMED_BY_FETCH_TOOL", "level": "L1_FETCH_TOOL_QUOTE", "checked": TODAY, "tool_retrieved_at": retr(r["fetch_note"]),
            "method": "WebFetch tool answer (a model-written answer about the page, usually a stored copy); not a byte-level check", "note": r["fetch_note"]}}
for s in REG.values():
    s["organization"] = organization(s)
    if s["source_id"].startswith("W") and "verification_v03" not in s:
        v = s["verification_v02"]; s["verification_v03"] = {**v, "level": "L1_FETCH_TOOL_QUOTE" if v["status"] == "CONFIRMED_BY_FETCH_TOOL" else "L0_NOT_VERIFIED"}
    elif "verification_v03" not in s:
        s["verification_v03"] = {**s["verification_v02"], "level": "L2_BYTE_VERIFIED"}
def vstatus(sid): return REG[sid]["verification_v03"]["status"]
GOOD = {"CONFIRMED_BY_FETCH_TOOL", "BYTE_VERIFIED_PINNED_SNAPSHOT", "BYTE_VERIFIED_CORPUS_COPY"}

# ---- snapshots (fetch-tool extracts; raw bytes need network access, see snapshot_web.py) ----
snapdir = SRC/"snapshots"
for sid, s in REG.items():
    if not sid.startswith("W"): continue
    v = s["verification_v03"]
    (snapdir/f"{sid}.json").write_text(json.dumps({"source_id": sid, "snapshot_type": "FETCH_TOOL_EXTRACT",
        "warning": "Not raw page bytes. The fetch tool returns a model-written answer about the page; the quote below is what it returned.",
        "organization": s["organization"], "title": s["title"], "url": s["url"], "page_date_shown": s.get("publication_date_text") or s.get("publication_date"),
        "status": v["status"], "tool_quote": s["excerpt"] if v["status"] == "CONFIRMED_BY_FETCH_TOOL" else v.get("quoted_text"),
        "tool_note": v.get("note"), "collected": v.get("checked")}, indent=1, ensure_ascii=False), encoding="utf-8")

def stamp(r, ids):
    r["source_verification"] = {i: vstatus(i) for i in ids}
    r["passage_status"] = "NO_PASSAGE" if not ids else "VERIFIED" if all(vstatus(i) in GOOD for i in ids) else "NOT_VERIFIED"
fill = lambda txt: re.sub(r"\{(\w\w\d\d)\}", lambda m: WID[m.group(1)], txt)
for r in EV:
    if r["data_class"] != "NATURAL_REAL_WORLD": continue
    res, sup, prop, flags, note = D.EV_AUDIT[r["case_id"]]
    r["audit_v03"] = {"audit_result": res, "passage_supports_claim": sup, "proposed_label_v03": prop, "label_changed": prop is not None,
        "directly_verified": res == "DIRECT_SUPPORT" and r["passage_status"] == "VERIFIED", "source_flags": flags, "note": fill(note),
        "original_document_resolved": r["case_origin"] == "real_sourced_claim",
        "status": "AI_AUDIT_PENDING_HUMAN_REVIEW"}
for r in CT:
    if r["data_class"] != "NATURAL_REAL_WORLD": continue
    res, cls, ass, conf, basis, flags, note = D.CT_AUDIT[r["case_id"]]
    changed = (cls != r["expected_classification"]) or (ass != r["contradiction_assessment"] and ass != "NOT_DETERMINABLE" and res == "RECLASSIFIED")
    r["audit_v03"] = {"audit_result": res, "proposed_classification_v03": cls, "proposed_assessment_v03": ass, "classification_or_basis_changed": bool(changed),
        "confidence": conf, "basis_evidence": basis, "source_flags": flags, "note": fill(note), "status": "AI_AUDIT_PENDING_HUMAN_REVIEW"}

def meta(sid):
    s = REG[sid]
    return {"source_id": sid, "title": s["title"], "publisher": s["publisher"], "url": s["url"], "publication_date": s["publication_date"],
            "retrieval_date": s["retrieval_date"], "document_id": s["document_id"], "source_type": s["source_type"], "upstream_attribution": None,
            "version_commit": None, "capture_method": s["capture_method"]}
def when(sid): s = REG[sid]; return f'{s["publisher"]}, {s.get("publication_date") or s.get("publication_date_text")}'
for claim_k, pass_k, lab, why, rel in D.NEW_EV:
    c, p = WID[claim_k], WID[pass_k]
    r = {"case_id": f"EV-{len(EV)+1:03d}", "claim": REG[c]["excerpt"], "expected_label": lab, "explanation": why, "domain": REG[p]["domain"],
         "source_ids": [p], "source_url": REG[p]["url"], "source_passage": f"[{p}] {REG[p]['excerpt']}", "evidence_refs": [], "source_metadata": [meta(p)],
         "case_origin": "real_sourced_claim", "unverifiable_type": None,
         "uncertainty_note": "Quotes come from a fetch tool's answer, not a saved page. Claim and passage are from different documents.",
         "label_status": "PENDING_HUMAN_REVIEW", "claim_source_id": c, "claim_source_url": REG[c]["url"], "data_class": "NATURAL_REAL_WORLD",
         "added_in": "0.3", "relation": rel, "audit_v03": {"audit_result": "NEW_IN_V03", "status": "AI_PROPOSED_PENDING_HUMAN_REVIEW"}}
    stamp(r, [p, c]); EV.append(r)
for a_k, b_k, cls, ass, conf, why in D.NEW_CT:
    a, b = WID[a_k], WID[b_k]
    side = lambda s: {"source_ids": [s], "url": REG[s]["url"], "passage": f"[{s}] {REG[s]['excerpt']}", "evidence_refs": [], "metadata": [meta(s)]}
    r = {"case_id": f"CT-{len(CT)+1:03d}", "statement_a": REG[a]["excerpt"], "statement_b": REG[b]["excerpt"], "source_a": side(a), "source_b": side(b),
         "expected_classification": cls, "subtype": None, "explanation": why, "relevant_context": f"A: {when(a)}. B: {when(b)}.", "domain": REG[a]["domain"],
         "case_origin": "real_sourced_pair", "synthetically_altered": False,
         "uncertainty_note": "Quotes come from a fetch tool's answer, not a saved page.", "label_status": "PENDING_HUMAN_REVIEW",
         "contradiction_assessment": ass, "assessment_reason": why, "data_class": "NATURAL_REAL_WORLD", "added_in": "0.3",
         "audit_v03": {"audit_result": "NEW_IN_V03", "confidence": conf, "status": "AI_PROPOSED_PENDING_HUMAN_REVIEW"}}
    stamp(r, [a, b]); CT.append(r)

PAPERS = json.load(open(SRC/"v0.3_fetch_records"/"paper_resolution.json", encoding="utf-8"))
for r in EV + CT:
    pr = PAPERS.get(r["case_id"])
    if pr and r["audit_v03"].get("audit_result"):
        r["audit_v03"]["original_paper"] = {"title": pr["title"], "doi": pr["doi"], "url": pr["url"], "status": pr["status"],
            "note": "Paper title taken from the corpus record (cord_id); DOI/URL located by web search and checked on the fetched page (fetch tool, L1)." if pr["doi"] else "Title known from corpus; no DOI/URL could be confirmed."}
def is_fragment(t):
    t = t.strip().lower()
    return len(t.split()) < 8 and (t.startswith(("by ", "unchanged", "with ", "to ", "from ")) or len(t.split()) < 6)
for r in EV + CT:
    if r.get("added_in") != "0.3": continue
    texts = [r["claim"]] if "claim" in r else [r["statement_a"], r["statement_b"]]
    if any(is_fragment(t) for t in texts):
        r["quality_flags"] = ["CLAIM_IS_QUOTE_FRAGMENT"]
        r["quality_note"] = "A statement is a verbatim fetch-tool fragment without its own subject; reviewers should judge it only with its source passage. Consider excluding from scoring."
for name, rows in (("evidence_cases.jsonl", EV), ("contradiction_cases.jsonl", CT)):
    (DS/name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for k in ("NATURAL_REAL_WORLD", "DERIVED_FROM_REAL_DATA", "SYNTHETICALLY_ALTERED"):
        (DS/"by_data_class"/f"{k}.{name}").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows if r["data_class"] == k), encoding="utf-8")
(SRC/"source_registry.json").write_text(json.dumps(list(REG.values()), indent=1, ensure_ascii=False), encoding="utf-8")
(SRC/"v03_unused_candidates.json").write_text(json.dumps({k: v for k, v in FR.items() if k not in WID}, indent=1, ensure_ascii=False), encoding="utf-8")
print("evidence", len(EV), "contradiction", len(CT), "new sources", len(used), "unused fetch records", len(FR) - len(used))
