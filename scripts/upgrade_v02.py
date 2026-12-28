"""v0.1 -> v0.2. Adds fields to the 300 existing records (IDs and source references unchanged),
appends 200 cases whose wording is unaltered published text, and records AI-proposed labels.
Run collect_sources.py first. Safe to re-run: always starts from datasets/v0.1/."""
import collections, csv, json, pathlib, re, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, SRC, DS = ROOT/"sources"/"raw", ROOT/"sources", ROOT/"datasets"
TODAY = "2026-12-27"
rd = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
(DS/"v0.1").mkdir(exist_ok=True)
for f in ("evidence_cases.jsonl", "contradiction_cases.jsonl"):
    if not (DS/"v0.1"/f).exists(): shutil.copy(DS/f, DS/"v0.1"/f)
EV, CT = rd(DS/"v0.1"/"evidence_cases.jsonl"), rd(DS/"v0.1"/"contradiction_cases.jsonl")
CORPORA = json.loads((SRC/"corpus_pins.json").read_text())
WEBV = json.loads((SRC/"web_verification.json").read_text())

def status(sid):
    if sid.startswith("W"): return WEBV.get(sid, {}).get("status", "NOT_CHECKED")
    return "BYTE_VERIFIED_CORPUS_COPY" if sid in CORPORA else "BYTE_VERIFIED_PINNED_SNAPSHOT"
GOOD = {"CONFIRMED_BY_FETCH_TOOL", "BYTE_VERIFIED_PINNED_SNAPSHOT", "BYTE_VERIFIED_CORPUS_COPY"}
def stamp(r, ids):
    r["source_verification"] = {i: status(i) for i in ids}
    r["passage_status"] = "NO_PASSAGE" if not ids else "VERIFIED" if all(status(i) in GOOD for i in ids) else "NOT_VERIFIED"

for r in EV:
    if r["case_origin"] == "real_sourced_claim": r["data_class"] = "NATURAL_REAL_WORLD"
    elif r["expected_label"] == "SUPPORTED": r["data_class"] = "DERIVED_FROM_REAL_DATA"
    else: r["data_class"] = "SYNTHETICALLY_ALTERED"   # false value, invented clause/assertion/future value
    stamp(r, r["source_ids"] + ([r["claim_source_id"]] if r.get("claim_source_id") else []))
    if r["case_id"] and r.get("claim_source_id") in ("W02", "W09") and r["expected_label"] == "CONTRADICTED":
        r["review_flag"] = "Difference may come from estimate vintage or denominator; reviewers should consider UNSUPPORTED."
    if r.get("unverifiable_type") == "EVIDENCE_INACCESSIBLE":
        x = "X%02d" % (sum(1 for q in EV[:EV.index(r)] if q.get("unverifiable_type") == "EVIDENCE_INACCESSIBLE") + 1)
        r["recheck_v02"] = {"date": TODAY, **WEBV[x]}
        if WEBV[x]["status"] == "ACCESSIBLE":
            r["review_flag"] = "URL opened on recheck. Keep only as a simulated-inaccessible replay case (no fixture)."

B = {"date": "CONTEXT_DATE", "def": "CONTEXT_DEFINITION", "meth": "CONTEXT_METHOD", "scope": "CONTEXT_SCOPE"}
X = "Contextual disagreement"
REAL = {  # case: (assessment, reason)
 "CT-001": ("CONTEXT_DATE", "Global latent-TB estimates from pages of different, partly unknown, vintages; the statements alone cannot show both describe the same estimate."),
 "CT-002": ("CONTEXT_DATE", "44% (WHO fact sheet) and 46% (a page titled with the 2025 report) may rest on different reference years or denominators."),
 "CT-003": ("CONTEXT_DATE", "Rankings refer to different years."), "CT-004": ("CONTEXT_METHOD", "Two excess-mortality models."),
 "CT-005": ("CONTEXT_DEFINITION", "Different counts of reported deaths."), "CT-006": ("CONTEXT_METHOD", "Multi-dataset mean versus a single series."),
 "CT-007": ("CONTEXT_METHOD", "Forecasts by different institutions (IMF, World Bank)."), "CT-008": ("CONTEXT_DATE", "IMF forecasts from different releases."),
 "CT-009": ("CONTEXT_DATE", "IMF forecasts from January and October."), "CT-010": ("CONTEXT_METHOD", "RBI and World Bank forecasts.")}
for r in CT:
    cls = r["expected_classification"]
    if r["case_id"] in REAL:
        a, why = REAL[r["case_id"]]
        if cls != X:
            r["v0_1_classification"], r["expected_classification"] = cls, X
            r["explanation"] = why
        r["contradiction_assessment"], r["assessment_reason"] = a, why
    elif cls == "AGREE":
        r["contradiction_assessment"], r["assessment_reason"] = "COMPATIBLE", "Both statements can be true."
    elif cls == X:
        r["contradiction_assessment"], r["assessment_reason"] = "CONTEXT_METHOD", "Unaltered values from two publishers' series."
    else:
        r["contradiction_assessment"], r["assessment_reason"] = "GENUINE", "One statement was altered so that both cannot be true."
    r["data_class"] = ("NATURAL_REAL_WORLD" if r["case_origin"] == "real_sourced_pair" else
                       "SYNTHETICALLY_ALTERED" if r["synthetically_altered"] else "DERIVED_FROM_REAL_DATA")
    stamp(r, r["source_a"]["source_ids"] + r["source_b"]["source_ids"])

exec((ROOT/"scripts"/"corpora.py").read_text())
exec((ROOT/"scripts"/"review_decisions.py").read_text())

def meta(sid, extra=None):
    s = CORPORA[sid]
    return {**{k: s[k] for k in ("source_id","title","publisher","url","publication_date","retrieval_date","document_id","source_type","version_commit","license")}, **(extra or {})}
def side(sid, text, ref, extra=None):
    return {"source_ids": [sid], "url": CORPORA[sid]["url"], "passage": f"[{sid}] {text}", "evidence_refs": [ref], "metadata": [meta(sid, extra)]}

pairs, claims = select_checkcovid()
hv = healthver_rows()
NAMES = {"N": "Numerical contradiction", "D": "Date and timeline contradiction", "E": "Entity contradiction",
         "F": "Factual contradiction", "L": "Logical contradiction", "X": X}
rejected = []
def add_pair(key, a_side, b_side, a, b, code, basis, why, extra):
    n = len(CT) + 1
    r = {"case_id": f"CT-{n:03d}", "statement_a": a, "statement_b": b, "source_a": a_side, "source_b": b_side,
         "expected_classification": NAMES[code], "subtype": None, "explanation": why, "relevant_context": extra, "domain": "health",
         "case_origin": "research_corpus_pair", "synthetically_altered": False, "data_class": "NATURAL_REAL_WORLD",
         "contradiction_assessment": B[basis] if basis else "GENUINE", "assessment_reason": why,
         "upstream_dataset_label": "REFUTE", "candidate_key": key,
         "uncertainty_note": "Pairing was made by the corpus authors. That both texts concern the same study or population is not confirmed.",
         "label_status": "PENDING_HUMAN_REVIEW"}
    stamp(r, a_side["source_ids"] + b_side["source_ids"]); CT.append(r)

for i, p in enumerate(pairs):
    d = CC_PAIRS[i]
    if d[0] == "R": rejected.append((f"P{i}", p["claim"].strip(), cc_text(p), d[1])); continue
    code, basis, why = d
    cref = {"source_id": "D-CC-CLAIMS", "keys": {"id": p["id"], "label": p["label"]}, "fields": {"claim": p["claim"]}}
    eref = {"source_id": "D-CC-CORPUS", "keys": {"cord_id": p["cord_id"]}, "fields": {"sentences": [e["sent_index"] for e in p["evidence_set"]]}}
    add_pair(f"P{i}", side("D-CC-CLAIMS", p["claim"].strip(), cref, {"original_news_url": None}),
             side("D-CC-CORPUS", cc_text(p), eref, {"paper_title": cc_doc(p)["title"], "cord_uid": p["cord_id"]}),
             p["claim"].strip(), cc_text(p), code, basis, why,
             f"A: news claim, original article not identified by the corpus. B: {cc_doc(p)['title']} (CORD-19 {p['cord_id']}).")
for hid, (code, basis, why) in HV_PAIRS.items():
    h = hv[hid]
    ref = {"source_id": h["sid"], "keys": {"id": hid}, "fields": {"claim": h["claim"], "evidence": h["evidence"], "label": "Refutes"}}
    add_pair(f"H{hid}", side(h["sid"], h["claim"].strip(), ref, {"original_claim_url": None}),
             side(h["sid"], h["evidence"].strip(), ref, {"original_paper_id": None}),
             h["claim"].strip(), h["evidence"].strip(), code, basis, why,
             "A: claim from a search-engine snippet. B: sentence(s) from a CORD-19 paper. The corpus records neither URL nor paper ID.")

LAB = {"S": "SUPPORTED", "P": "PARTIALLY_SUPPORTED", "U": "UNSUPPORTED", "C": "CONTRADICTED"}
for i, c in enumerate(claims):
    lab, why = CLAIM_REVIEW.get(i, ("S", "The cited sentences state the claim's material points, allowing paraphrase and rounding."))
    if c["label"] == "NOTENOUGHINFO" and i not in CLAIM_REVIEW:
        lab, why = "U", "The cited sentences are on the topic but do not establish the claim."
    n = len(EV) + 1
    cref = {"source_id": "D-CC-CLAIMS", "keys": {"id": c["id"], "label": c["label"]}, "fields": {"claim": c["claim"]}}
    eref = {"source_id": "D-CC-CORPUS", "keys": {"cord_id": c["cord_id"]}, "fields": {"sentences": [e["sent_index"] for e in c["evidence_set"]]}}
    r = {"case_id": f"EV-{n:03d}", "claim": c["claim"].strip(), "expected_label": LAB[lab], "explanation": why, "domain": "health",
         "source_ids": ["D-CC-CORPUS"], "source_url": CORPORA["D-CC-CORPUS"]["url"], "source_passage": "[D-CC-CORPUS] " + cc_text(c),
         "evidence_refs": [eref], "claim_ref": cref,
         "source_metadata": [meta("D-CC-CORPUS", {"paper_title": cc_doc(c)["title"], "cord_uid": c["cord_id"]})],
         "claim_source_id": "D-CC-CLAIMS", "claim_source_url": CORPORA["D-CC-CLAIMS"]["url"], "original_news_url": None,
         "case_origin": "research_corpus_claim", "data_class": "NATURAL_REAL_WORLD", "upstream_dataset_label": c["label"],
         "unverifiable_type": None, "uncertainty_note": "Original news article is not identified by the corpus.",
         "label_status": "PENDING_HUMAN_REVIEW"}
    stamp(r, ["D-CC-CORPUS", "D-CC-CLAIMS"]); EV.append(r)

# Provenance correction: Check-COVID REFUTE claims are annotator-written negations of a journalist claim
# (Wang et al., ACL 2023 Findings, sec. 3.2), so they are not natural contradictions.
_grp = collections.defaultdict(set)
for x in _jl("D-CC-CLAIMS"):
    if x["is_auth"]: _grp[x["id"].rsplit("_", 1)[0]].add(" ".join(re.findall(r"\w+", x["claim"].lower())))
for r in CT:
    if r.get("case_origin") == "research_corpus_pair" and r["source_a"]["source_ids"] == ["D-CC-CLAIMS"]:
        r["data_class"] = "DERIVED_FROM_REAL_DATA"
        r["construction"] = "ANNOTATOR_WRITTEN_NEGATION_OF_NEWS_CLAIM"
        r["uncertainty_note"] += " Statement A was written by a corpus annotator as the negation of a journalist's claim, so the contradiction was constructed, not found in the wild."
for r in EV:
    if r.get("case_origin") == "research_corpus_claim":
        g = r["claim_ref"]["keys"]["id"].rsplit("_", 1)[0]
        if len(_grp[g]) == 1: r["construction"] = "JOURNALIST_SENTENCE_UNEDITED"
        else:
            r["data_class"] = "DERIVED_FROM_REAL_DATA"; r["construction"] = "POSSIBLY_ANNOTATOR_NEGATION"
            r["uncertainty_note"] += " Its claim group has two wordings and the corpus does not say which is the journalist original, so this wording may be an annotator negation."
for name, rows in (("evidence_cases.jsonl", EV), ("contradiction_cases.jsonl", CT)):
    (DS/name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    d = DS/"by_data_class"; d.mkdir(exist_ok=True)
    for k in ("NATURAL_REAL_WORLD", "DERIVED_FROM_REAL_DATA", "SYNTHETICALLY_ALTERED"):
        (d/f"{k}.{name}").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows if r["data_class"] == k), encoding="utf-8")
with open(ROOT/"reports"/"rejected_candidates.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["candidate", "claim", "passage", "reason_not_a_contradiction"]); w.writerows(rejected)

reg = {s["source_id"]: s for s in json.loads((SRC/"source_registry.json").read_text())}
reg.update({k: dict(v) for k, v in CORPORA.items()})
for sid, s in reg.items():
    s["verification_v02"] = {"status": status(sid), "checked": TODAY, **{k: v for k, v in WEBV.get(sid, {}).items() if k != "status"}}
(SRC/"source_registry.json").write_text(json.dumps(list(reg.values()), indent=1, ensure_ascii=False), encoding="utf-8")
print(len(EV), len(CT), len(rejected))
