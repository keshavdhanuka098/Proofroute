"""Uncertainty = P(response is not fully correct). python ml.py [--synthetic]"""
import argparse, json, random, re, sqlite3, zlib
import joblib, numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss, precision_score, recall_score, roc_auc_score

CATS = ["general", "arithmetic", "multi", "text", "sort", "count"]
def features(prompt, category, tier, answer, latency_ms, tokens):
    return [len(prompt), len(prompt.split()), len(re.findall(r"\d", prompt)), prompt.count("\n"),
            CATS.index(category) if category in CATS else 0, ["ember", "quartz", "vector", "atlas"].index(tier),
            len(answer), len(re.findall(r"(?i)\b(maybe|might|unsure|approximately|cannot|not sure)\b", answer)),
            latency_ms, tokens]

def split(case_id):
    """By prompt, so one prompt never crosses splits."""
    b = zlib.crc32(case_id.encode()) % 10
    return "train" if b < 6 else "val" if b < 8 else "test"

def ece(y, p, bins=10):
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean() for b in set(idx)))

def train(rows, synthetic, out="uncertainty.joblib", threshold=0.2):
    """rows: dicts with case_id, label, x, source."""
    want = "synthetic" if synthetic else "real"
    rows = [r for r in rows if r["source"] == want]
    d = {}
    for s in ("train", "val", "test"):
        part = [r for r in rows if split(r["case_id"]) == s]
        X = np.array([r["x"] for r in part]); y = np.array([int(r["label"] != "correct") for r in part])
        if len(set(y)) < 2: raise SystemExit(f"{want} {s} split needs both classes (has {len(y)} rows). Collect more data.")
        d[s] = X, y
    m = RandomForestClassifier(300, min_samples_leaf=3, random_state=0).fit(*d["train"])
    cal = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(m.predict_proba(d["val"][0])[:, 1], d["val"][1])
    X, y = d["test"]; p = cal.predict(m.predict_proba(X)[:, 1]); hat = p >= threshold
    report = {"data_source": want, "rows": {s: len(v[1]) for s, v in d.items()}, "test_error_rate": float(y.mean()),
              "auroc": float(roc_auc_score(y, p)), "precision": float(precision_score(y, hat, zero_division=0)),
              "recall": float(recall_score(y, hat, zero_division=0)), "brier": float(brier_score_loss(y, p)),
              "ece": ece(y, p), "threshold": threshold}
    joblib.dump({"model": m, "cal": cal, "source": want, "report": report}, out)
    return report

class Predictor:
    def __init__(self, path, allow_synthetic=False):
        a = joblib.load(path)  # pickle: load only files you trained
        if a["source"] != "real" and not allow_synthetic: raise ValueError("refusing a synthetic model for live use")
        self.m, self.cal, self.source = a["model"], a["cal"], a["source"]
    def __call__(self, *args):
        return float(self.cal.predict(self.m.predict_proba([features(*args)])[:, 1])[0])

def synthetic_rows(n=600):
    """Pipeline smoke test only. These labels are invented."""
    rng = random.Random(0); rows = []
    for i in range(n):
        prompt = "add " + "7" * rng.randint(1, 30); tier = rng.choice(["ember", "quartz", "vector"])
        bad = rng.random() < min(0.9, len(prompt) / 40)
        rows.append({"case_id": f"s{i}", "source": "synthetic", "label": "incorrect" if bad else "correct",
                     "x": features(prompt, "arithmetic", tier, "1", 100, 10)})
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--synthetic", action="store_true"); ap.add_argument("--db", default="proofroute.db")
    a = ap.parse_args()
    if a.synthetic: rows, out, rep = synthetic_rows(), "synthetic.joblib", "report_synthetic.json"
    else:
        c = sqlite3.connect(a.db); c.row_factory = sqlite3.Row
        rows = [dict(r) | {"x": features(r["prompt"], r["category"], r["tier"], r["response"], r["latency_ms"], r["tokens"])} for r in c.execute("select * from inference")]
        out, rep = "uncertainty.joblib", "report_real.json"
    r = train(rows, a.synthetic, out); open(rep, "w").write(json.dumps(r, indent=2)); print(json.dumps(r, indent=2))
