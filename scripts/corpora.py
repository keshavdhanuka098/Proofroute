# Shared loaders for the two research corpora (exec'd by upgrade_v02.py).
import json, random, re, csv
def _jl(sid): return [json.loads(l) for l in open(RAW/f"{sid}.jsonl", encoding="utf-8") if l.strip()]
_DOCS = {str(x["cord_id"]): x for x in _jl("D-CC-CORPUS")}
def cc_doc(r): return _DOCS[str(r["cord_id"])]
def cc_text(r): return " ".join(cc_doc(r)["abstract"][e["sent_index"]] for e in r["evidence_set"])
def select_checkcovid():
    """Journalist-written ("extracted") claims only. All REFUTE records, then 80 SUPPORT + 20 NOTENOUGHINFO
    claims whose wording is not used in a pair (fixed seed)."""
    ex = [r for r in _jl("D-CC-CLAIMS") if r["is_auth"]]
    norm = lambda s: " ".join(re.findall(r"\w+", s.lower()))
    pairs = [r for r in ex if r["label"] == "REFUTE"]
    seen, claims = {norm(r["claim"]) for r in pairs}, []
    for lab, n in (("SUPPORT", 80), ("NOTENOUGHINFO", 20)):
        pool = [r for r in ex if r["label"] == lab]; random.Random(7).shuffle(pool); k = 0
        for r in pool:
            if k < n and norm(r["claim"]) not in seen and len(r["claim"].split()) >= 5:
                claims.append(r); seen.add(norm(r["claim"])); k += 1
    return pairs, claims
def healthver_rows():
    out = {}
    for split in ("TRAIN", "DEV", "TEST"):
        with open(RAW/f"D-HV-{split}.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f): out[int(r["id"])] = {**r, "sid": f"D-HV-{split}"}
    return out
