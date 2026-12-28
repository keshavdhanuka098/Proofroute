"""Download pinned source snapshots and verify them. Usage:
  python collect_sources.py            download at the pinned commits and check SHA-256
  python collect_sources.py --pin      (maintainer) pin the current commits
  python collect_sources.py --check-web  re-fetch web pages and confirm each excerpt is still there
"""
import datetime, hashlib, html, json, pathlib, re, subprocess, sys, tempfile, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, SRC = ROOT / "sources" / "raw", ROOT / "sources"
# id: repo, path, title, publisher, upstream attribution, domain
DATA = {
 "D-OWID-CO2": ("owid/co2-data", "owid-co2-data.csv", "Data on CO2 and Greenhouse Gas Emissions", "Our World in Data", "Global Carbon Project and others (see repository codebook)", "climate"),
 "D-OWID-ENERGY": ("owid/energy-data", "owid-energy-data.csv", "Data on Energy", "Our World in Data", "Energy Institute, Ember, EIA (see repository codebook)", "energy"),
 "D-OWID-COVID": ("owid/covid-19-data", "public/data/latest/owid-covid-latest.csv", "COVID-19 dataset: latest values", "Our World in Data", "WHO and others (see repository documentation)", "health"),
 "D-WB-POP": ("datasets/population", "data/population.csv", "Population, total (SP.POP.TOTL)", "DataHub datasets (mirror)", "World Bank, World Development Indicators", "demographics"),
 "D-WB-GDP": ("datasets/gdp", "data/gdp.csv", "GDP, current US$", "DataHub datasets (mirror)", "World Bank, World Development Indicators", "economy"),
 "D-WB-CPI": ("datasets/inflation", "data/inflation-consumer.csv", "Inflation, consumer prices (annual %)", "DataHub datasets (mirror)", "World Bank", "economy"),
 "D-NOAA-CO2": ("datasets/co2-ppm", "data/co2-annmean-mlo.csv", "Mauna Loa annual mean CO2", "DataHub datasets (mirror)", "NOAA Global Monitoring Laboratory", "climate"),
 "D-TEMP": ("datasets/global-temp", "data/annual.csv", "Global annual temperature anomalies", "DataHub datasets (mirror)", "See repository datapackage.json", "climate"),
}

def corpora():
    """Research corpora added in v0.2, pinned in sources/corpus_pins.json."""
    RAW.mkdir(parents=True, exist_ok=True)
    ok = True
    for sid, p in json.loads((SRC / "corpus_pins.json").read_text()).items():
        f = RAW / f"{sid}.{p['path'].rsplit('.', 1)[1].replace('json', 'jsonl')}"
        if not f.exists():
            with urllib.request.urlopen(p["url"], timeout=120) as r: f.write_bytes(r.read())
        good = hashlib.sha256(f.read_bytes()).hexdigest() == p["sha256"]
        ok &= good; print(sid, "OK" if good else "SHA-256 MISMATCH")
    return ok

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ProofRoute-eval/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r: return r.read()

def pin():
    out = {}
    for sid, (repo, path, title, pub, up, dom) in DATA.items():
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", f"https://github.com/{repo}", d], check=True)
            sha, when = subprocess.check_output(["git", "-C", d, "log", "-1", "--format=%H %cs"], text=True).split()
        url = f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
        body = get(url); (RAW / f"{sid}.csv").write_bytes(body)
        out[sid] = {"source_id": sid, "source_type": "dataset", "title": title, "publisher": pub, "upstream_attribution": up,
            "url": url, "publication_date": None, "publication_date_evidence": None, "version_commit": sha, "version_commit_date": when,
            "retrieval_date": datetime.date.today().isoformat(), "document_id": f"github:{repo}@{sha}:{path}",
            "sha256": hashlib.sha256(body).hexdigest(), "domain": dom}
        print("pinned", sid, sha[:8], when)
    (SRC / "dataset_pins.json").write_text(json.dumps(out, indent=1))

def fetch():
    bad = 0
    for sid, s in json.loads((SRC / "dataset_pins.json").read_text()).items():
        f = RAW / f"{sid}.csv"
        if not f.exists(): f.write_bytes(get(s["url"]))
        ok = hashlib.sha256(f.read_bytes()).hexdigest() == s["sha256"]; bad += not ok
        print(sid, "OK" if ok else "CHECKSUM MISMATCH")
    return bad

def check_web():
    norm = lambda t: " ".join(t.replace("\u2019", "'").replace("**", "").split()).lower()
    out = {}
    for s in json.loads((SRC / "web_sources.json").read_text()):
        try:
            text = norm(html.unescape(re.sub(r"<[^>]+>", " ", get(s["url"]).decode("utf-8", "replace"))))
            out[s["source_id"]] = "EXCERPT_FOUND" if norm(s["excerpt"]) in text else "EXCERPT_NOT_FOUND"
        except Exception as e: out[s["source_id"]] = f"FETCH_FAILED: {type(e).__name__}"
        print(s["source_id"], out[s["source_id"]])
    (ROOT / "reports" / "web_excerpt_check.json").write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    if "--pin" in sys.argv: pin()
    elif "--check-web" in sys.argv: check_web()
    else:
        failed = fetch(); ok = corpora(); sys.exit(1 if failed or not ok else 0)
