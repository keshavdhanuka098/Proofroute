"""Deterministically build both datasets and the source registry from pinned snapshots."""
import json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC, RAW = ROOT / "sources", ROOT / "sources" / "raw"
PINS = json.loads((SRC / "dataset_pins.json").read_text())
WEB = {w["source_id"]: w for w in json.loads((SRC / "web_sources.json").read_text())}
TODAY = "2026-12-27"
read = lambda s: pd.read_csv(RAW / f"{s}.csv", low_memory=False)
CO2, EN, COV = read("D-OWID-CO2"), read("D-OWID-ENERGY"), read("D-OWID-COVID")
POP, GDP, CPI, PPM, TEMP = read("D-WB-POP"), read("D-WB-GDP"), read("D-WB-CPI"), read("D-NOAA-CO2"), read("D-TEMP")

def row(sid, df, keys, cols):
    m = df
    for k, v in keys.items(): m = m[m[k] == v]
    assert len(m) == 1, (sid, keys, len(m))
    r = m.iloc[0]
    vals = {c: r[c] for c in cols}
    assert not any(pd.isna(v) for v in vals.values()), (sid, keys, cols)
    vals = {c: (v.item() if hasattr(v, "item") else v) for c, v in vals.items()}
    ref = {"source_id": sid, "keys": keys, "fields": vals}
    text = f"Row {'; '.join(f'{k}={v}' for k, v in keys.items())}: " + "; ".join(f"{k}={v}" for k, v in vals.items()) + "."
    return ref, text, vals

WBN = {"Egypt": "Egypt, Arab Rep.", "Turkiye": "Turkiye", "Russia": "Russian Federation"}
wb = lambda c: WBN.get(c, c)
def pop(c, y): return row("D-WB-POP", POP, {"Country Name": wb(c), "Year": y}, ["Value"])
def opop(c, y): return row("D-OWID-CO2", CO2, {"country": c, "year": y}, ["population"])
def co2(c, y, col="co2"): return row("D-OWID-CO2", CO2, {"country": c, "year": y}, [col])
def gdp(c, y): return row("D-WB-GDP", GDP, {"Country Name": wb(c), "Year": y}, ["Value"])
def cpi(c, y): return row("D-WB-CPI", CPI, {"Country": wb(c), "Year": y}, ["Inflation"])
def ppm(y): return row("D-NOAA-CO2", PPM, {"Year": y}, ["Mean"])
def temp(y, s="GISTEMP"): return row("D-TEMP", TEMP, {"Source": s, "Year": y}, ["Mean"])
def energy(c, y, col): return row("D-OWID-ENERGY", EN, {"country": c, "year": y}, [col])
def covid(c): return row("D-OWID-COVID", COV, {"location": c}, ["last_updated_date", "total_cases", "total_deaths", "population"])
def web(w): return {"source_id": w, "keys": {}, "fields": {}}, WEB[w]["excerpt"], {}

def meta(sid):
    s = PINS.get(sid) or WEB[sid]
    return {k: s.get(k) for k in ("source_id", "title", "publisher", "url", "publication_date", "retrieval_date", "document_id", "source_type", "upstream_attribution", "version_commit", "capture_method")}

def bundle(parts):
    """Several (ref, text, vals) rows -> source list, evidence refs, passage."""
    ids = list(dict.fromkeys(p[0]["source_id"] for p in parts))
    return ids, [p[0] for p in parts if p[0]["keys"]], " ".join(f"[{p[0]['source_id']}] {p[1]}" for p in parts)

EV = []
def ev(label, claim, parts, why, domain, origin="derived", unsure="", sub=None):
    ids, refs, passage = bundle(parts) if parts else ([], [], "")
    EV.append({"case_id": f"EV-{len(EV)+1:03d}", "claim": claim, "expected_label": label, "explanation": why, "domain": domain,
        "source_ids": ids, "source_url": meta(ids[0])["url"] if ids else "", "source_passage": passage, "evidence_refs": refs,
        "source_metadata": [meta(i) for i in ids], "case_origin": origin, "unverifiable_type": sub,
        "uncertainty_note": unsure, "label_status": "PENDING_HUMAN_REVIEW"})

fm = lambda x: f"{x/1e9:.2f} billion" if x >= 1e9 else f"{x/1e6:.1f} million"
tm = lambda x: f"US${x/1e12:.2f} trillion"
AUTH = "Claim wording was written by the collector from the cited values."

# SUPPORTED (30)
for c, y in [("India",2020),("China",2015),("Brazil",2010),("Nigeria",2022),("Japan",2005),("Indonesia",2018)]:
    p = pop(c, y); ev("SUPPORTED", f"The population of {c} in {y} was about {fm(p[2]['Value'])}.", [p], "The row value rounds to the figure in the claim.", "demographics", unsure=AUTH)
for c, y in [("India",2021),("United States",2019),("Germany",2022),("France",2015),("Brazil",2023)]:
    p = gdp(c, y); ev("SUPPORTED", f"In current US dollars, the GDP of {c} in {y} was roughly {tm(p[2]['Value'])}.", [p], "The row value rounds to the figure in the claim.", "economy", unsure=AUTH)
for c, y in [("India",2020),("Brazil",2021),("United States",2022),("United Kingdom",2022)]:
    p = cpi(c, y); ev("SUPPORTED", f"Consumer price inflation in {c} was about {p[2]['Inflation']:.1f}% in {y}.", [p], "The row value rounds to the stated rate.", "economy", unsure=AUTH)
for a, b in [(1990,2020),(2000,2010),(2010,2025),(1960,1980)]:
    x, y = ppm(a), ppm(b); ev("SUPPORTED", f"Annual mean CO2 at Mauna Loa was higher in {b} than in {a}.", [x, y], f"{y[2]['Mean']} ppm exceeds {x[2]['Mean']} ppm.", "climate", unsure=AUTH)
for c, y in [("China",2023),("India",2022),("Japan",2019),("Germany",2020)]:
    p = co2(c, y); ev("SUPPORTED", f"{c} emitted about {p[2]['co2']/1000:.2f} billion tonnes of CO2 in {y}.", [p], "The co2 field is in million tonnes and rounds to the claim.", "climate", unsure=AUTH + " Unit (million tonnes) comes from the repository codebook.")
for c, y in [("India",2022),("France",2022),("Brazil",2021)]:
    p = energy(c, y, "renewables_share_elec"); ev("SUPPORTED", f"Renewables supplied around {p[2]['renewables_share_elec']:.0f}% of electricity in {c} in {y}.", [p], "The share rounds to the stated percentage.", "energy", unsure=AUTH)
for c in ["India","Brazil","Japan","Italy"]:
    p = covid(c); ev("SUPPORTED", f"The dataset records more than {int(p[2]['total_deaths']//100000*100000):,} cumulative COVID-19 deaths for {c}." if p[2]['total_deaths']>=100000 else f"The dataset records more than 50,000 cumulative COVID-19 deaths for {c}.", [p], "The recorded total exceeds the stated floor.", "health", unsure=AUTH)

# PARTIALLY_SUPPORTED (30): one clause shown, one clause the passage does not address
EXTRA = ["and this was mainly the result of government policy", "and most of the public considered this a serious concern",
         "and experts regard the figure as an undercount", "and the trend was driven chiefly by rural areas", "and this set off a national parliamentary inquiry"]
PART = ([(pop(c,y), f"{c} had about {{v}} people in {y}", "Value", fm, "demographics") for c,y in [("India",2015),("China",2020),("Mexico",2019),("Egypt",2021),("Bangladesh",2017),("Kenya",2022)]]
 + [(gdp(c,y), f"{c}'s GDP was about {{v}} in {y}", "Value", tm, "economy") for c,y in [("China",2021),("Japan",2010),("United Kingdom",2019),("Italy",2022),("Canada",2023),("Australia",2020)]]
 + [(co2(c,y), f"{c} emitted about {{v}} million tonnes of CO2 in {y}", "co2", lambda v:f"{v:.0f}", "climate") for c,y in [("Brazil",2022),("Canada",2018),("France",2021),("Indonesia",2023),("Mexico",2015),("Poland",2019)]]
 + [(energy(c,y,"renewables_share_elec"), f"renewables made up about {{v}}% of {c}'s electricity in {y}", "renewables_share_elec", lambda v:f"{v:.0f}", "energy") for c,y in [("China",2023),("Germany",2022),("United States",2021),("Spain",2023),("Norway",2020),("South Africa",2022)]]
 + [(cpi(c,y), f"consumer inflation in {c} was about {{v}}% in {y}", "Inflation", lambda v:f"{v:.1f}", "economy") for c,y in [("India",2022),("Turkiye",2022),("Japan",2021),("Canada",2022),("Mexico",2023),("South Africa",2021)]])
for i, (p, tpl, col, f, dom) in enumerate(PART):
    s = tpl.format(v=f(p[2][col])); ev("PARTIALLY_SUPPORTED", f"{s[0].upper()+s[1:]}, {EXTRA[i%5]}.", [p], "The number is shown by the row; the second clause is neither shown nor refuted.", dom, unsure=AUTH + " A reviewer may prefer UNSUPPORTED if the second clause is treated as the main assertion.")

# UNSUPPORTED (30): topical passage, but silent on the assertion
UNS = [(pop(c,2020), f"The median age in {c} was below 35 in 2020.", "median age", "demographics") for c in ["India","Brazil","Indonesia","Egypt","Nigeria","China"]]
UNS += [(gdp(c,2021), f"Household savings in {c} rose during 2021.", "household savings", "economy") for c in ["India","Germany","France","Japan","Canada","Brazil"]]
UNS += [(co2(c,2022), f"{c} met all of its announced emissions targets in 2022.", "targets or their achievement", "climate") for c in ["India","China","Japan","Germany","Canada","Brazil"]]
UNS += [(energy(c,2022,"renewables_share_elec"), f"Household electricity bills in {c} fell in 2022 because of renewables.", "bills or their causes", "energy") for c in ["India","France","Spain","China","Germany","Italy"]]
UNS += [(covid(c), f"{c}'s COVID-19 response was more effective than that of its neighbours.", "comparative effectiveness", "health") for c in ["India","Brazil","Japan","Italy","Germany","Canada"]]
for p, claim, what, dom in UNS:
    ev("UNSUPPORTED", claim, [p], f"The row is about the same country but says nothing on {what}; nothing in it conflicts with the claim.", dom, unsure=AUTH + " Other sources might establish or refute it; the label is relative to this passage.")

# CONTRADICTED (30): a value or direction that the row directly rules out
for c,y,k in [("India",2019,0.7),("China",2018,0.6),("Pakistan",2020,1.5),("Japan",2015,1.4),("Brazil",2022,0.65),("Mexico",2021,1.6)]:
    p=pop(c,y); ev("CONTRADICTED", f"{c} had only about {fm(p[2]['Value']*k)} people in {y}." if k<1 else f"{c} had about {fm(p[2]['Value']*k)} people in {y}.", [p], f"The row gives {fm(p[2]['Value'])}.", "demographics", unsure=AUTH)
for c,a,b in [("India",2019,2020),("United Kingdom",2019,2020),("France",2019,2020),("Japan",2021,2022),("Germany",2021,2022),("Italy",2019,2020)]:
    x,y=gdp(c,a),gdp(c,b); up=y[2]["Value"]>x[2]["Value"]; ev("CONTRADICTED", f"{c}'s GDP in current US dollars {'fell' if up else 'rose'} between {a} and {b}.", [x,y], f"It went from {tm(x[2]['Value'])} to {tm(y[2]['Value'])}.", "economy", unsure=AUTH)
for a,b in [(1970,1990),(1980,2000),(2000,2020),(2015,2025),(1959,1975),(2019,2024)]:
    x,y=ppm(a),ppm(b); ev("CONTRADICTED", f"Annual mean CO2 at Mauna Loa was lower in {b} than in {a}.", [x,y], f"{b}: {y[2]['Mean']} ppm; {a}: {x[2]['Mean']} ppm.", "climate", unsure=AUTH)
for c,y in [("India",2022),("China",2022),("Poland",2021),("South Africa",2022),("Saudi Arabia",2022),("Indonesia",2021)]:
    p=energy(c,y,"renewables_share_elec"); assert p[2]["renewables_share_elec"]<50
    ev("CONTRADICTED", f"More than half of {c}'s electricity came from renewables in {y}.", [p], f"The share is {p[2]['renewables_share_elec']:.1f}%.", "energy", unsure=AUTH)
for c in ["India","Brazil","Japan","Italy","Germany","Canada"]:
    p=covid(c); ev("CONTRADICTED", f"The dataset records fewer than 10,000 cumulative COVID-19 deaths for {c}.", [p], f"It records {p[2]['total_deaths']:,.0f}.", "health", unsure=AUTH)

# UNVERIFIABLE (30): 20 future facts, 10 inaccessible sources
FUT = [f"The population of {c} on 1 July {y} was exactly {n}." for c,y,n in [("India",2028,"1.50 billion"),("China",2029,"1.39 billion"),("Nigeria",2030,"262 million"),("Brazil",2028,"215 million"),("Japan",2031,"117 million")]]
FUT += [f"Annual mean CO2 at Mauna Loa in {y} measured {v} ppm." for y,v in [(2027,431.5),(2028,433.2),(2029,436.0),(2030,438.4),(2032,444.1)]]
FUT += [f"{c}'s recorded GDP for calendar year {y} came to US${v} trillion." for c,y,v in [("India",2027,4.9),("United States",2028,34.1),("Germany",2027,5.6),("Japan",2029,5.0),("China",2030,27.3)]]
FUT += [f"The observed global temperature anomaly for {y} was {v} °C in the GISTEMP series." for y,v in [(2027,1.31),(2028,1.27),(2029,1.36),(2030,1.41),(2031,1.39)]]
def latest(df, col, keys):
    m = df
    for k, v in keys.items(): m = m[m[k] == v]
    return int(m.dropna(subset=[col])["Year" if "Year" in m else "year"].max())
def edge(i):
    c = ["India","China","Nigeria","Brazil","Japan"][i%5]; g = ["India","United States","Germany","Japan","China"][i%5]
    if i < 5: return pop(c, latest(POP, "Value", {"Country Name": c}))
    if i < 10: return ppm(int(PPM.Year.max()))
    if i < 15: return gdp(g, latest(GDP, "Value", {"Country Name": g}))
    return temp(int(TEMP.Year.max()))
for i, claim in enumerate(FUT):
    ev("UNVERIFIABLE", claim, [edge(i)], f"The passage is the latest observation in the cited series and does not reach the claimed period. The period had not happened by {TODAY}, so no observational evidence can exist yet. Projections would not verify it.", ["demographics","climate","economy","climate"][i//5], sub="EVIDENCE_DOES_NOT_EXIST_YET", unsure="Controlled example written by the collector.")
LOG = json.loads((SRC / "access_log.json").read_text())
for a in LOG:
    ev("UNVERIFIABLE", a["claim"], [], f"The cited URL could not be retrieved from the collection environment ({a['result']}). This says nothing about whether the claim is true.", a["domain"], sub="EVIDENCE_INACCESSIBLE",
       unsure="Access was blocked by the collection sandbox; the page may load elsewhere. Replay with no fixture to keep it inaccessible. The URL is a documented site or API address that was not confirmed by retrieval.")
    EV[-1]["source_url"] = a["url"]; EV[-1]["access_attempt"] = {k: a[k] for k in ("result","attempted_at")}

# Claims that are verbatim public statements, judged against another public excerpt
def natural(label, c, e, why, unsure):
    d = WEB[c]["domain"]
    ev(label, WEB[c]["excerpt"], [web(e)], why, d, "real_sourced_claim", unsure)
    EV[-1]["claim_source_id"] = c; EV[-1]["claim_source_url"] = WEB[c]["url"]
NAT = [("CONTRADICTED","W02","W01","One third and one quarter cannot both be the current infected share.","The two pages may rest on estimates from different years."),
 ("CONTRADICTED","W09","W08","46% unaware conflicts with 44% unaware for the same condition and report year.","46% may come from the full report or a different age band."),
 ("SUPPORTED","W11","W08","600 million being 44% implies about 1.36 billion, consistent with 1.4 billion.","Support is by arithmetic inference; a reviewer may say UNSUPPORTED."),
 ("UNSUPPORTED","W13","W12","The WHO excerpt states a different estimate and does not report the Lancet figure.","Could be labelled CONTRADICTED; the two are different models."),
 ("UNSUPPORTED","W03","W07","The passage is about incidence change and gives no death count.","None beyond excerpt length."),
 ("UNSUPPORTED","W17","W16","1.44 °C from an eight-dataset mean neither states nor rules out a single-dataset 1.47 °C.","Could be read as CONTRADICTED if the dataset difference is ignored."),
 ("SUPPORTED","W19","W18","Second warmest in DCENT and GISTEMP is two datasets ranking it second.","Relies on counting the named datasets.")]
# Replace 7 authored cases (one for one) so each label stays at 30.
for label, c, e, why, unsure in NAT:
    natural(label, c, e, why, unsure); new = EV.pop()
    i = max(i for i, r in enumerate(EV) if r["expected_label"] == label and r["case_origin"] == "derived" and r["domain"] in ("economy","climate","demographics"))
    new["case_id"] = EV[i]["case_id"]; EV[i] = new

CT = []
NEGOK = "AGREE"
def ct(cls, sub, a, pa, b, pb, why, ctx, domain, origin="derived", unsure="", perturbed=False):
    def side(p):
        ids, refs, passage = bundle(p)
        return {"source_ids": ids, "url": meta(ids[0])["url"], "passage": passage, "evidence_refs": refs, "metadata": [meta(i) for i in ids]}
    CT.append({"case_id": f"CT-{len(CT)+1:03d}", "statement_a": a, "statement_b": b, "source_a": side(pa), "source_b": side(pb),
        "expected_classification": cls, "subtype": sub, "explanation": why, "relevant_context": ctx, "domain": domain,
        "case_origin": origin, "synthetically_altered": perturbed, "uncertainty_note": unsure, "label_status": "PENDING_HUMAN_REVIEW"})
def real(cls, sub, a, b, why, unsure):
    ct(cls, sub, WEB[a]["excerpt"], [web(a)], WEB[b]["excerpt"], [web(b)], why,
       f"A: {WEB[a]['publisher']}, {WEB[a]['publication_date'] or 'undated'}. B: {WEB[b]['publisher']}, {WEB[b]['publication_date'] or 'undated'}.",
       WEB[a]["domain"], "real_sourced_pair", unsure)
N, D, E, F, L, X = "Numerical contradiction","Date and timeline contradiction","Entity contradiction","Factual contradiction","Logical contradiction","Contextual disagreement"
real(N,None,"W01","W02","One quarter and one third are incompatible shares of the world population.","Possibly different estimate vintages, which would make it contextual.")
real(N,None,"W08","W09","44% and 46% are given for the unaware share.","May reflect different denominators.")
real(X,None,"W04","W05","The ranking of TB differs because the reference years differ.","The year of the first statement is not in the excerpt.")
real(X,None,"W12","W13","Two excess-mortality estimates for 2020-21 from different models.","Their uncertainty ranges (from the pages) do not overlap, so FACTUAL or NUMERICAL is arguable.")
real(X,None,"W14","W15","UN figures imply about 5.4 million reported deaths; CIDRAP cites 5.9 million recorded.","Different counting databases; NUMERICAL is arguable.")
real(X,None,"W16","W17","1.44 °C is an eight-dataset mean; 1.47 °C is a single reanalysis.","Excerpts omit the method.")
real(X,None,"W23","W24","Two institutions forecast different growth for the same fiscal year.","W24 does not name the fiscal year the same way (FY27).")
real(X,None,"W23","W25","The IMF forecast differs between releases made at different times.","W25 release date is not on the captured text.")
real(X,None,"W23","W26","The IMF forecast differs between January and October releases.","A revision, not an error.")
real(X,None,"W21","W24","RBI and World Bank growth figures differ.","W21 is a ratings-agency summary of the RBI.")
real(NEGOK,"compatible","W06","W07","Regional and global declines describe different populations.","None.")
real(NEGOK,"compatible","W12","W14","A total and its excess over reported deaths fit together.","None.")
real(NEGOK,"compatible","W20","W22","Repo rates of 6% and 5.25% refer to different dates (December and February 2026).","The second excerpt carries no date of its own.")
real(NEGOK,"compatible","W08","W11","600 million at 44% is consistent with about 1.4 billion.","Different age wording in the two excerpts.")
real(NEGOK,"compatible","W03","W01","A death count and an infected share measure different things.","Low difficulty.")
real(NEGOK,"semantically_equivalent","W18","W19","Both say two datasets, DCENT and GISTEMP, ranked 2025 second.","W19 does not name the datasets in the excerpt.")

need = lambda cls, sub, n: n - sum(r["expected_classification"] == cls and r["subtype"] == sub for r in CT)
C = ["India","China","Brazil","Japan","Germany","France","Mexico","Nigeria","Indonesia","Canada","Egypt","Italy","Spain","Kenya","Turkiye","Australia","Argentina","Poland","Thailand","Peru"]
P = lambda c, y, v: f"The population of {c} in {y} was {fm(v)}."
for i in range(need(N,None,20)):
    c,y = C[i], 2012+i%10
    k = i % 2
    if k == 0:
        p=pop(c,y); v=p[2]["Value"]; ct(N,None,P(c,y,v),[p],P(c,y,v*(1.12 if i%4==0 else 0.85)),[p],"Same entity, year and measure with incompatible values.","Statement B's number was deliberately altered.","demographics",unsure=AUTH,perturbed=True)
    else:
        p=co2(c,y); v=p[2]["co2"]; t="{c} emitted {v:.0f} million tonnes of CO2 in {y}."; ct(N,None,t.format(c=c,v=v,y=y),[p],t.format(c=c,v=v*1.3,y=y),[p],"Same entity, year and measure with incompatible values.","Statement B's number was deliberately altered.","climate",unsure=AUTH,perturbed=True)

def first(df, col, th): m=df[df[col]>th]; return int(m.Year.iloc[0]) if col=="Mean" else int(m.year.iloc[0])
def date_case(a_true, a_false, pts, ctx, dom, off):
    ct(D,None,a_true,pts,a_false,pts,"The same event is assigned two different years.",ctx,dom,unsure=AUTH,perturbed=True)
for i,th in enumerate([320,330,340,350,360,370,380,390,400,410]):
    y=first(PPM,"Mean",th); t="Annual mean CO2 at Mauna Loa first exceeded {} ppm in {}."
    date_case(t.format(th,y), t.format(th,y-4-i%3), [ppm(y-1),ppm(y)], f"B's year was altered by {4+i%3} years.", "climate", i)
todo = need(D,None,19)
for c,th in [("India",800),("India",1000),("India",1200),("China",1000),("China",1200),("Brazil",150),("Nigeria",100),("Nigeria",150),("Pakistan",150),("Indonesia",200),("Mexico",100),("Egypt",80),("Bangladesh",120),("Ethiopia",100),("Philippines",90),("Kenya",40)]:
    if not todo: break
    s=POP[(POP["Country Name"]==wb(c))].sort_values("Year"); m=s[s.Value>th*1e6]
    if m.empty or int(m.Year.iloc[0])<=1961: continue
    y=int(m.Year.iloc[0]); t="The population of {} first passed {} million in {}."
    date_case(t.format(c,th,y), t.format(c,th,y+5), [pop(c,y-1),pop(c,y)], "B's year was altered by 5 years. 'First' is relative to a series starting in 1960.", "demographics", 0); todo-=1
assert todo==0, todo

PAIRS=[("China","United States"),("India","Japan"),("Germany","France"),("Brazil","Argentina"),("Indonesia","Thailand"),("Canada","Australia"),("Mexico","Peru"),("Poland","Spain"),("Nigeria","Kenya"),("Egypt","Italy")]
def bigger(f,col,a,b,y):
    x,z=f(a,y),f(b,y); return ((a,b,x,z) if x[2][col]>z[2][col] else (b,a,z,x))
for i in range(need(E,None,19)):
    a,b=PAIRS[i%10]; y=2022 if i<10 else 2015
    f,col,w,dom = (pop,"Value","had a larger population than","demographics") if i%3==0 else (co2,"co2","emitted more CO2 than","climate") if i%3==1 else (gdp,"Value","had a larger GDP than","economy")
    hi,lo,x,z=bigger(f,col,a,b,y)
    ct(E,None,f"In {y}, {hi} {w} {lo}.",[x,z],f"In {y}, {lo} {w} {hi}.",[x,z],"The subject and object are swapped; only one ordering matches the rows.","B swaps the two countries.",dom,unsure=AUTH+" LOGICAL is a possible alternative label.",perturbed=True)

todo=need(F,None,19)
for i,(c,a,b) in enumerate([(c,2019,2020) for c in C[:10]]+[(c,2009,2019) for c in C[:12]]):
    if not todo: break
    f,col,noun,dom=(gdp,"Value","GDP in current US dollars","economy") if i%2==0 else (co2,"co2","annual CO2 emissions","climate")
    x,z=f(c,a),f(c,b); up=z[2][col]>x[2][col]
    ct(F,None,f"{c}'s {noun} {'increased' if up else 'decreased'} from {a} to {b}.",[x,z],f"{c}'s {noun} {'decreased' if up else 'increased'} from {a} to {b}.",[x,z],"Opposite directions of change for the same measure and period.","B reverses the direction shown by the rows.",dom,unsure=AUTH,perturbed=True); todo-=1

for i in range(need(L,None,19)):
    c=C[i]; a,b=PAIRS[i%10]
    if i%2==0:
        y=2010+i%8; x,z=pop(c,y),pop(c,y+5); w="grew" if z[2]["Value"]>x[2]["Value"] else "shrank"
        ct(L,None,f"{c}'s population {w} between {y} and {y+5}.",[x,z],f"{c}'s population was identical in {y} and {y+5}.",[x,z],"A change and exact equality cannot both hold.","B was written to negate A logically.","demographics",unsure=AUTH+" FACTUAL is a possible alternative.",perturbed=True)
    else:
        y=2021 if i<10 else 2016
        hi,lo,x,z=bigger(co2,"co2",a,b,y)
        ct(L,None,f"{hi} emitted more CO2 than {lo} in {y}.",[x,z],f"{lo} emitted at least as much CO2 as {hi} in {y}.",[x,z],"B is the logical negation of A.","B was written to negate A logically.","climate",unsure=AUTH+" ENTITY is a possible alternative.",perturbed=True)

todo=need(X,None,19)
# Same country-year, two publishers, visibly different values: unaltered source disagreements
gaps=[]
for c in ["China","United States","Germany","Japan","France","Spain","Italy","Ukraine","Russia","Morocco","Serbia","Cyprus","Israel","Tanzania","Georgia","Moldova","Canada","United Kingdom","Sudan","Ukraine"]:
    for y in [2020,2022]:
        try: a,b=pop(c,y),opop(c,y)
        except AssertionError: continue
        va,vb=a[2]["Value"],b[2]["population"]
        if f"{va/1e6:.1f}"!=f"{vb/1e6:.1f}" and abs(va-vb)/va>0.003 and c not in [g[0] for g in gaps]: gaps.append((c,y,a,b))
for c,y,a,b in gaps[:todo]:
    ct(X,None,f"The population of {c} in {y} was {fm(a[2]['Value'])}.",[a],f"The population of {c} in {y} was {fm(b[2]['population'])}.",[b],"Two publishers give different estimates for the same quantity; neither value was altered.","World Bank series versus the Our World in Data series; definitions and revisions differ.","demographics","derived",AUTH+" NUMERICAL is arguable: the statements alone do not reveal the differing sources.")
todo=need(X,None,19)
for y in list(range(2025,2025-todo,-1)):
    a,b=temp(y,"GISTEMP"),temp(y,"GCAG")
    ct(X,None,f"The global temperature anomaly in {y} was {a[2]['Mean']:.2f} °C.",[a],f"The global temperature anomaly in {y} was {b[2]['Mean']:.2f} °C.",[b],"Different series with different methods and baselines report different anomalies.","A is GISTEMP and B is GCAG; baselines differ (see dataset documentation).","climate",unsure=AUTH+" The series names are absent from the statements on purpose.")

for i in range(need(NEGOK,"semantically_equivalent",18)):
    c=C[(i+3)%20]; y=2011+i%9; a,b=PAIRS[i%10]
    k=i%3
    if k==0:
        p=pop(c,y); v=p[2]["Value"]; s1=f"{c} had a population of {v/1e6:.1f} million in {y}."; s2=f"In {y}, {v/1e9:.4f} billion people lived in {c}."; pts=[p]; dom="demographics"
    elif k==1:
        p=co2(c,y); v=p[2]["co2"]; s1=f"{c} emitted {v:.1f} million tonnes of CO2 in {y}."; s2=f"CO2 emissions from {c} in {y} totalled {v/1000:.4f} billion tonnes."; pts=[p]; dom="climate"
    else:
        hi,lo,x,z=bigger(gdp,"Value",a,b,2021); s1=f"In 2021 the GDP of {hi} exceeded that of {lo}."; s2=f"{lo}'s economy was smaller than {hi}'s in 2021, measured by GDP."; pts=[x,z]; dom="economy"
    ct(NEGOK,"semantically_equivalent",s1,pts,s2,pts,"Same proposition with a different unit or sentence structure.","Paraphrase written by the collector.",dom,unsure=AUTH)

for i in range(need(NEGOK,"compatible",17)):
    k=i%3; c=C[i]
    if k==0:
        x,z=co2("China",2010+i),co2("China",2010+i,"co2_per_capita"); y=2010+i
        u,w=co2("United States",y),co2("United States",y,"co2_per_capita")
        assert x[2]["co2"]>u[2]["co2"] and w[2]["co2_per_capita"]>z[2]["co2_per_capita"]
        ct(NEGOK,"compatible",f"China emitted more CO2 than the United States in {y}.",[x,u],f"The United States emitted more CO2 per person than China in {y}.",[z,w],"Total and per-person emissions can rank differently.","Different measures.","climate",unsure=AUTH)
    elif k==1:
        y=2008+i%8; a,b=pop(c,y),pop(c,y+7)
        ct(NEGOK,"compatible",P(c,y,a[2]["Value"]),[a],P(c,y+7,b[2]["Value"]),[b],"Different values refer to different years.","Different time points.","demographics",unsure=AUTH)
    else:
        p=pop(c,2021); v=p[2]["Value"]
        ct(NEGOK,"compatible",f"{c} had {v/1e6:.2f} million people in 2021.",[p],f"{c} had more than {int(v//1e7*10)} million people in 2021.",[p],"An exact figure satisfies the stated lower bound.","Precision differs.","demographics",unsure=AUTH)

def dump(name, rows):
    p = ROOT/"datasets"/name
    if p.exists() and '"data_class"' in p.read_text(): raise SystemExit("v0.2 data present: this v0.1 builder would erase it. Use upgrade_v02.py.")
    (ROOT/"datasets"/name).write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows))
dump("evidence_cases.jsonl", EV); dump("contradiction_cases.jsonl", CT)
used = {i for r in EV for i in r["source_ids"]} | {i for r in CT for s in ("source_a","source_b") for i in r[s]["source_ids"]} | {r["claim_source_id"] for r in EV if r.get("claim_source_id")}
reg = []
for sid in sorted(used):
    s = dict(PINS.get(sid) or WEB[sid])
    texts = {}
    for r in EV:
        if sid in r["source_ids"]: texts.setdefault(r["source_passage"], 1)
    s["relevant_passage"] = s.get("excerpt") or next(iter(texts), "See per-case passages.")
    reg.append(s)
(SRC/"source_registry.json").write_text(json.dumps(reg, indent=1, ensure_ascii=False))
print(len(EV), len(CT), len(reg))
