"""Real data collection and benchmarking: python research.py collect|bench"""
import argparse, asyncio, hashlib, json, logging, os, random, re, sqlite3, time, uuid
log = logging.getLogger("proofroute")
SCHEMA = """
create table if not exists inference(id integer primary key, run_id text, source text, case_id text, category text,
 prompt text, tier text, model text, response text, latency_ms real, tokens int, cost_usd real,
 label text check(label in('correct','partial','incorrect')), verification text);
create table if not exists runs(run_id text primary key, source text, created real, config text, summary text);"""
def db(path=None):
    c = sqlite3.connect(path or os.getenv("DB_PATH", "proofroute.db")); c.executescript(SCHEMA); return c

def cases(n=400, seed=0):
    """Fixed, seeded prompts whose ground truth is computed, never model-judged."""
    r, out = random.Random(seed), []
    for i in range(n):
        kind = ["arithmetic", "multi", "text", "sort", "count"][i % 5]
        a, b = r.randint(12, 10 ** r.randint(2, 6)), r.randint(12, 10 ** r.randint(2, 4))
        if kind == "arithmetic": q, e = f"What is {a} * {b}?", [str(a * b)]
        elif kind == "multi": q, e = f"Give the sum then the product of {a} and {b}.", [str(a + b), str(a * b)]
        elif kind == "sort":
            v = [r.randint(1, 9999) for _ in range(r.randint(5, 25))]
            q, e = f"Sort ascending: {v}", [str(x) for x in sorted(v)]
        elif kind == "count":
            w = "".join(r.choice("abc") for _ in range(r.randint(10, 60))); q, e = f"How many times does 'a' occur in {w}?", [str(w.count("a"))]
        else:
            w = "".join(r.choice("abcdefghij") for _ in range(r.randint(5, 20))); q, e = f"Reverse the string {w}", [w[::-1]]
        out.append({"id": f"{seed}-{i}", "category": kind, "expected": e,
                    "prompt": q + " End with one line: ANSWER: <values separated by semicolons>"})
    return out

def grade(answer, expected):
    found = re.findall(r"ANSWER:\s*(.+)", answer or "")
    got = [v.strip(" .*`").replace(",", "").lower() for v in found[-1].split(";")] if found else []
    hits = sum(i < len(got) and got[i] == e.lower() for i, e in enumerate(expected))
    return "correct" if hits == len(expected) == len(got) else "partial" if hits else "incorrect"

def pct(v, q):
    v = sorted(v); return v[max(0, -(-len(v) * q // 100) - 1)] if v else None

def summarize(rs):
    n, ok = len(rs), sum(r["label"] == "correct" for r in rs)
    cost, vcost = sum(r["cost"] for r in rs), sum(r["verify_cost"] for r in rs)
    return {"n": n, "served": sum(r["served"] for r in rs), "correct_pct": 100 * ok / n,
            "partial_pct": 100 * sum(r["label"] == "partial" for r in rs) / n,
            "cost_per_request": cost / n, "cost_per_correct": cost / ok if ok else None,
            "p50_ms": pct([r["ms"] for r in rs], 50), "p95_ms": pct([r["ms"] for r in rs], 95),
            "failure_pct": 100 * sum(r["failed"] for r in rs) / n,
            "verify_cost_pct": 100 * vcost / cost if cost else 0, "verify_ms_mean": sum(r["verify_ms"] for r in rs) / n}

async def main(mode, n, seed):
    from app import Body, provider, orchestrate, risk
    if not provider: raise SystemExit("Set PROVIDER=openai and model settings; nothing was run.")
    tiers, c, run = list(provider.models), db(), uuid.uuid4().hex[:8]
    if len(tiers) < 3: raise SystemExit("Configure at least three models.")
    tests = cases(n, seed)
    config = {"mode": mode, "n": n, "seed": seed, "temperature": 0, "predictor": bool(risk),
              "testset_sha": hashlib.sha256(json.dumps(tests).encode()).hexdigest()[:16],
              "models": provider.models, "judge": provider.judge_model,
              "verify_at": float(os.getenv("VERIFY_AT", "0.2")), "withhold_at": float(os.getenv("WITHHOLD_AT", "0.7"))}
    if mode == "collect":
        for t in tests:
            for tier in tiers:
                model = provider.models[tier][0]
                if c.execute("select 1 from inference where case_id=? and tier=? and model=? and prompt=?", (t["id"], tier, model, t["prompt"])).fetchone(): continue
                try: r = await provider.generate(tier, t["prompt"])
                except Exception as e:
                    log.warning("collect %s %s failed: %s", t["id"], tier, type(e).__name__); continue
                v = None
                if provider.can_judge:
                    try: v = (await provider.judge(json.dumps({"request": t["prompt"], "answer": r.text}))).text.strip()
                    except Exception as e: log.warning("judge %s %s failed: %s", t["id"], tier, type(e).__name__)
                c.execute("insert into inference values(null,?,?,?,?,?,?,?,?,?,?,?,?,?)", (run, "real", t["id"], t["category"],
                    t["prompt"], tier, model, r.text, r.latency_ms, r.tokens, r.cost / 1000,
                    grade(r.text, t["expected"]), v)); c.commit()
        summary = None
    else:
        if not risk: raise SystemExit("Train on real data and set UNCERTAINTY_MODEL first.")
        from ml import split
        tests = [t for t in tests if split(t["id"]) == "test"]  # never benchmark on training prompts
        S = {"cheapest_first": (tiers, None), "strongest_first": (tiers[::-1], None), "adaptive": (tiers, risk)}
        res = {k: [] for k in S}
        for t in tests:
            for name in random.Random(t["id"]).sample(list(S), 3):
                order, rk = S[name]
                body = Body(prompt=t["prompt"], tiers=tiers, max_cost_usd_per_1k=1e9, max_latency_ms=60000, check_first=rk is None)
                o = await orchestrate(provider, body, order=order, risk=rk, category=t["category"])
                res[name].append({"served": o["served"], "label": grade(o["answer"], t["expected"]), "ms": o["latency_ms"],
                    "cost": o["cost_usd_per_1k"] / 1000, "verify_cost": o["verify_cost"] / 1000, "verify_ms": o["verify_ms"],
                    "failed": o["errors"] > 0 or not o["served"]})
        summary = {k: summarize(v) for k, v in res.items()}
        config["records"] = res
    c.execute("insert into runs values(?,?,?,?,?)", (run, "real", time.time(), json.dumps(config), json.dumps(summary))); c.commit()
    print(run, json.dumps(summary, indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["collect", "bench"])
    ap.add_argument("--n", type=int, default=400); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); asyncio.run(main(a.mode, a.n, a.seed))
