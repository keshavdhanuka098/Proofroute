#!/usr/bin/env python3
"""Capture RAW page bytes for the web sources and check that each excerpt is in them.

Run this on a machine whose network can reach rbi.org.in, worldbank.org, who.int etc.
(The workspace used to build v0.3 could not, so v0.3 has NO raw snapshots.)

  python -I scripts/snapshot_web.py --capture            # download -> sources/raw_web/W*.bin + .meta.json
  python -I scripts/snapshot_web.py --verify             # re-check excerpts against stored bytes
  python -I scripts/snapshot_web.py --capture --only W40 W41
  python -I scripts/snapshot_web.py --capture --base-url http://127.0.0.1:8000   # local test

Only L1 sources (CONFIRMED_BY_FETCH_TOOL) are promoted to L2 by --verify, and only by a human
re-running it; this script never edits the datasets or registry.
"""
import argparse, hashlib, html, json, re, sys, urllib.request, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "sources" / "raw_web"
REG = ROOT / "sources" / "source_registry.json"
OUT = ROOT / "reports" / "raw_snapshot_check.json"


def norm(t):
    t = html.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I))
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = t.replace("\u2013", "-").replace("\u2014", "-").replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip().lower()


def web_sources(only=None):
    for s in json.load(open(REG)):
        if not s["url"].startswith("http") or s.get("source_type", "").startswith("corpus"):
            continue
        if s["source_id"].startswith("W") and (not only or s["source_id"] in only):
            yield s


def capture(args):
    RAW.mkdir(parents=True, exist_ok=True)
    for s in web_sources(args.only):
        url = s["url"]
        if args.base_url:
            url = args.base_url.rstrip("/") + "/" + s["source_id"] + ".html"
        req = urllib.request.Request(url, headers={"User-Agent": "ProofRoute-eval-snapshot/0.3"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data, ctype, code = r.read(), r.headers.get("Content-Type", ""), r.status
        except Exception as e:
            print(s["source_id"], "FAILED", type(e).__name__, e); continue
        (RAW / (s["source_id"] + ".bin")).write_bytes(data)
        meta = {"source_id": s["source_id"], "url": s["url"], "fetched_from": url, "http_status": code,
                "content_type": ctype, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "captured_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        (RAW / (s["source_id"] + ".meta.json")).write_text(json.dumps(meta, indent=1))
        print(s["source_id"], "ok", len(data), "bytes")


def verify(args):
    res = {}
    for s in web_sources(args.only):
        f = RAW / (s["source_id"] + ".bin")
        if not f.exists():
            res[s["source_id"]] = "NO_RAW_CAPTURE"; continue
        meta = json.load(open(RAW / (s["source_id"] + ".meta.json")))
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            res[s["source_id"]] = "HASH_MISMATCH"; continue
        text = norm(data.decode("utf-8", "replace"))
        ex = norm(s.get("relevant_passage") or "")
        res[s["source_id"]] = "EXCERPT_FOUND_IN_RAW" if ex and ex in text else "EXCERPT_NOT_FOUND_IN_RAW"
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    from collections import Counter
    print(dict(Counter(res.values())))
    return 0 if all(v == "EXCERPT_FOUND_IN_RAW" for v in res.values()) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", action="store_true"); ap.add_argument("--verify", action="store_true")
    ap.add_argument("--only", nargs="*"); ap.add_argument("--base-url")
    a = ap.parse_args()
    if a.capture: capture(a)
    if a.verify: sys.exit(verify(a))
    if not (a.capture or a.verify): ap.print_help()
