#!/usr/bin/env python3
"""Build blinded reviewer sheets, audit queue and adjudication workbook from v0.3.
Reads datasets/ and sources/ only; never changes them. Run: python -I build_review_package.py"""
import collections, csv, hashlib, json, random, re, shutil, sys, zipfile
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

OUT = Path(__file__).resolve().parents[1]; ROOT = OUT.parent
SEED = 30552
EV_LABELS = ["SUPPORTED","PARTIALLY_SUPPORTED","UNSUPPORTED","CONTRADICTED","UNVERIFIABLE","REJECT_SOURCE"]
CT_LABELS = ["Numerical contradiction","Date and timeline contradiction","Entity contradiction","Factual contradiction",
             "Logical contradiction","Contextual disagreement","AGREE","NOT_COMPARABLE","REJECT_SOURCE"]
BASIS = ["GENUINE","DATE","DEFINITION","SCOPE","METHOD"]
SRC = ["VERIFIED","PASSAGE_NOT_FOUND","PASSAGE_ALTERED","PAGE_INACCESSIBLE","LINK_WITHHELD","NOT_CHECKED"]
# these files carry upstream dataset labels, so reviewers must not be sent to them
LABELLED = ("Check-COVID_all.json", "HealthVer/")
WITHHELD = "WITHHELD until adjudication (source file contains labels)"

if not (ROOT/"datasets").is_dir(): sys.exit("rebuilding needs the full repository: evaluation/datasets/ not found")
def load(name): return [json.loads(l) for l in open(ROOT/"datasets"/name, encoding="utf-8")]
ev, ct = load("evidence_cases.jsonl"), load("contradiction_cases.jsonl")
hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/"datasets").rglob("*.jsonl")}

def clean(p): return re.sub(r"\[(?:D-[A-Z0-9-]+|W\d+)\]\s*", "", p or "")
def link(u): return "" if not u else (WITHHELD if any(k in u for k in LABELLED) else u)

def reasons(r, kind):
    a = r.get("audit_v03") or {}; why = []
    if r["passage_status"] == "NOT_VERIFIED": why.append("passage or cited source not verified")
    bad = [k for k,v in r.get("source_verification",{}).items() if not re.search("VERIFIED|CONFIRMED", v)]
    if bad: why.append("source unverified: " + ",".join(bad))
    if a.get("audit_result") in {"RECLASSIFIED","CONTEXT_BASIS_WEAK","SOURCE_PROBLEM","CONTRADICTION_LABEL_QUESTIONED",
                                 "INDIRECT_OR_OVERSTATED","CLAIM_SOURCE_INACCESSIBLE"}: why.append("prior AI audit: "+a["audit_result"])
    if a.get("label_changed") or a.get("classification_or_basis_changed"): why.append("AI audit proposes a different label/basis")
    if a.get("confidence") == "LOW": why.append("low AI confidence")
    if r.get("review_flag"): why.append("review flag")
    if r.get("quality_flags"): why.append("quote fragment")
    if kind=="CT" and r.get("added_in") and r.get("contradiction_assessment")=="GENUINE": why.append("new news-reported genuine pair")
    return why

def notes(r, kind):
    """Coordinator information that does not change priority on its own."""
    n=[]
    if r["passage_status"]=="NO_PASSAGE": n.append("no passage: simulated-inaccessible replay case")
    urls=[r.get("source_url"),r.get("claim_source_url")] if kind=="EV" else [r["source_a"]["url"],r["source_b"]["url"]]
    if any(u and any(k in u for k in LABELLED) for u in urls): n.append("coordinator must verify withheld link")
    if "CONFIRMED_BY_FETCH_TOOL" in r.get("source_verification",{}).values(): n.append("fetch-tool quote only (not byte verified)")
    return n

queue = []
for kind, recs in (("EV",ev),("CT",ct)):
    for r in recs:
        why = reasons(r,kind)
        tier = "P1" if why else {"NATURAL_REAL_WORLD":"P2","DERIVED_FROM_REAL_DATA":"P3","SYNTHETICALLY_ALTERED":"P4"}[r["data_class"]]
        queue.append(dict(case_id=r["case_id"], kind=kind, tier=tier, data_class=r["data_class"], why=why, notes=notes(r,kind), rec=r))
assert len(queue)==552 and len({q["case_id"] for q in queue})==552
assert all(q["rec"]["label_status"]=="PENDING_HUMAN_REVIEW" for q in queue)

# batches: 1 = every P1 plus as many random controls; 2 = other natural; 3+ = derived and synthetic mixed
rng = random.Random(SEED)
for kind in ("EV","CT"):
    q = [x for x in queue if x["kind"]==kind]
    p1 = [x for x in q if x["tier"]=="P1"]; rest=[x for x in q if x["tier"]!="P1"]
    controls = rng.sample(rest, min(len(p1),len(rest)))
    for x in p1+controls: x["batch"]=1
    other=[x for x in rest if "batch" not in x]
    for x in other:
        if x["tier"]=="P2": x["batch"]=2
    mix=[x for x in other if x["tier"]!="P2"]; rng.shuffle(mix)
    for i,x in enumerate(mix): x["batch"]=3 + (i*2)//len(mix)

def locator(refs):
    out=[]
    for e in refs:
        if e.get("source_id")=="D-CC-CLAIMS" or e.get("source_id","").startswith("D-HV"): continue   # keys reveal upstream labels
        d={**e.get("keys",{}), **({"sentences":e["fields"]["sentences"]} if "sentences" in e.get("fields",{}) else {})}
        out.append(", ".join(f"{k}={v}" for k,v in d.items()))
    return " ; ".join(out)

def ev_row(r):
    md = r.get("source_metadata",[])
    title = " ; ".join(dict.fromkeys(m.get("paper_title") or m["title"] for m in md))
    loc = locator(r.get("evidence_refs",[]))
    paper = ((r.get("audit_v03") or {}).get("original_paper") or {}).get("url","")
    return dict(claim=r["claim"], passage=clean(r["source_passage"]) or "(no passage available)", source_title=title,
                passage_source_url=link(r["source_url"]), claim_source_url=link(r.get("claim_source_url")),
                original_paper_url=paper, locator=loc)

def ct_row(r):
    d=dict(statement_a=r["statement_a"], statement_b=r["statement_b"])
    for s in "ab":
        src=r["source_"+s]
        d["passage_"+s]=clean(src["passage"]) or "(no passage available)"
        d["title_"+s]=" ; ".join(dict.fromkeys(m.get("paper_title") or m["title"] for m in src["metadata"]))
        d["date_"+s]=" ; ".join(dict.fromkeys(m["publication_date"] for m in src["metadata"] if m.get("publication_date")))
        d["url_"+s]=link(src["url"])
        d["locator_"+s]=locator(src.get("evidence_refs",[]))
    return d

def sheet(ws, header, rows, inputs, lists):
    ws.append(header)
    for row in rows:
        ws.append([row.get(h,"") for h in header])
        for c in ws[ws.max_row]:
            if isinstance(c.value,str):
                c.data_type="s"                                # never evaluate source text as a formula
                if c.value.startswith("http"): c.hyperlink=c.value
            c.alignment=Alignment(wrap_text=True, vertical="top"); c.font=Font(name="Arial",size=10)
    for i,h in enumerate(header,1):
        col=ws.cell(1,i).column_letter; top=ws.cell(1,i)
        top.font=Font(name="Arial",bold=True); top.fill=PatternFill("solid",fgColor="FFF2CC" if h in inputs else "D9E1F2")
        ws.column_dimensions[col].width = 55 if h.startswith(("claim","passage","statement")) and not h.endswith("url") else 24
        if h in lists and rows:
            dv=DataValidation(type="list", formula1='"%s"'%",".join(lists[h]), allow_blank=True, showErrorMessage=True)
            ws.add_data_validation(dv); dv.add(f"{col}2:{col}{len(rows)+1}")
    ws.freeze_panes="C2"; ws.auto_filter.ref=ws.dimensions

def has_human_input(path, inputs):
    wb=load_workbook(path, read_only=True)
    for ws in wb.worksheets:
        it=ws.iter_rows(values_only=True); h=next(it,())
        idx=[i for i,n in enumerate(h) if n in inputs]
        if any(row[i] not in (None,"","PENDING_HUMAN_REVIEW") for row in it for i in idx): return True
    return False

EV_IN=["source_check","human_label","reviewer_notes"]
CT_IN=["source_check","a_matches_passage","b_matches_passage","contradiction_basis","human_label","reviewer_notes"]
ADJ_IN=["r1_label","r2_label","adjudicated_label","adjudicated_basis","adjudicator_name","adjudication_date","rationale"]
targets=[OUT/f"reviewer_{n}"/f"reviewer_{n}_annotations.xlsx" for n in (1,2)]+[OUT/"coordinator"/"adjudication.xlsx"]
for t in targets:
    if t.exists() and has_human_input(t, set(EV_IN+CT_IN+ADJ_IN)-{"r1_label","r2_label"}):
        sys.exit(f"refusing to overwrite human input in {t}")
for d in ("reviewer_1","reviewer_2","coordinator"): (OUT/d).mkdir(exist_ok=True)

key=[]
for n in (1,2):
    wb=Workbook(); info=wb.active; info.title="START_HERE"
    for a,b in [("reviewer_name",""),("review_date (YYYY-MM-DD)",""),("I worked independently (yes/no)",""),
                ("Fill only","the yellow-headed columns, plus the two cells above for name and date"),
                ("Order","batch 1 first, then 2, 3, 4"),("Read first","REVIEWER_INSTRUCTIONS.md"),
                ("Example (not a real item)","claim 'Town X had 5,000 people'; passage 'Town X population: 5,012' -> source_check VERIFIED, human_label SUPPORTED")]:
        info.append([a,b])
    info.column_dimensions["A"].width=34; info.column_dimensions["B"].width=100
    for c in ("B1","B2","B3"): info[c].fill=PatternFill("solid",fgColor="FFF2CC")
    for kind,tab,fn,inputs,labels in (("EV","Evidence",ev_row,EV_IN,EV_LABELS),("CT","Contradiction",ct_row,CT_IN,CT_LABELS)):
        r=random.Random(f"{SEED}-{n}-{kind}")
        items=[x for x in queue if x["kind"]==kind]; r.shuffle(items); items.sort(key=lambda x:x["batch"])
        rows=[]
        for i,x in enumerate(items,1):
            iid=f"R{n}-{kind[0]}{i:03d}"; key.append(dict(item_id=iid, reviewer=f"reviewer_{n}", case_id=x["case_id"]))
            rows.append(dict(item_id=iid, batch=x["batch"], **fn(x["rec"])))
        cols=list(rows[0])
        lists={"source_check":SRC,"human_label":labels,"contradiction_basis":BASIS,"a_matches_passage":["YES","NO"],"b_matches_passage":["YES","NO"]}
        sheet(wb.create_sheet(tab), cols+inputs, rows, inputs, lists)
    wb.save(OUT/f"reviewer_{n}"/f"reviewer_{n}_annotations.xlsx")
    shutil.copy(OUT/"REVIEWER_INSTRUCTIONS.md", OUT/f"reviewer_{n}"/"REVIEWER_INSTRUCTIONS.md")

def writecsv(path, rows):
    with open(path,"w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
writecsv(OUT/"coordinator"/"ITEM_KEY.csv", key)
order={"P1":0,"P2":1,"P3":2,"P4":3}
writecsv(OUT/"coordinator"/"audit_priority_queue.csv",
  [dict(case_id=x["case_id"],task=x["kind"],priority=x["tier"],batch=x["batch"],data_class=x["data_class"],
        reasons="; ".join(x["why"]),notes="; ".join(x["notes"]),label_status="PENDING_HUMAN_REVIEW")
   for x in sorted(queue,key=lambda x:(order[x["tier"]],-len(x["why"]),x["case_id"]))])

# adjudication workbook (no AI labels inside)
wb=Workbook(); wb.remove(wb.active)
for kind,tab,labels in (("EV","Evidence",EV_LABELS),("CT","Contradiction",CT_LABELS)):
    rows=[]
    for x in sorted((x for x in queue if x["kind"]==kind), key=lambda x:(x["batch"],x["case_id"])):
        r=x["rec"]; base=ev_row(r) if kind=="EV" else ct_row(r)
        urls=[r.get("source_url"),r.get("claim_source_url")] if kind=="EV" else [r["source_a"]["url"],r["source_b"]["url"]]
        base["full_source_urls"]="\n".join(dict.fromkeys(u for u in urls if u))
        rows.append(dict(case_id=x["case_id"],batch=x["batch"],final_status="PENDING_HUMAN_REVIEW",**base))
    cols=list(rows[0])
    sheet(wb.create_sheet(tab), cols+ADJ_IN, rows, ADJ_IN, {"adjudicated_label":labels,"adjudicated_basis":BASIS})
wb.save(OUT/"coordinator"/"adjudication.xlsx")

assert hashes=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in hashes}
for n in (1,2):
    with zipfile.ZipFile(OUT/f"reviewer_{n}_package.zip","w",zipfile.ZIP_DEFLATED) as z:
        for f in sorted((OUT/f"reviewer_{n}").iterdir()): z.write(f,f.name)
print("tiers",dict(sorted(collections.Counter((x["kind"],x["tier"]) for x in queue).items())))
print("batches",dict(sorted(collections.Counter((x["kind"],x["batch"]) for x in queue).items())))
c=collections.Counter(w.split(":")[0] if w.startswith("source unverified") else w for x in queue for w in x["why"]+x["notes"]); print(dict(c))
