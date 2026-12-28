"""Runs collect -> train -> bench against a fake HTTP provider. Plumbing check only; data is discarded."""
import asyncio, json, re, zlib, httpx
import app as A, ml, research

def handler(req):
    m = json.loads(req.content); user = m["messages"][1]["content"]
    if m["model"] == "j": text = "PASS"
    else:
        right = zlib.crc32((m["model"] + user).encode()) % 2
        x = re.search(r"(\d+) \* (\d+)", user)
        text = f"ANSWER: {int(x[1]) * int(x[2]) if x and right else 0}"
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": {"total_tokens": 9}})

def test_end_to_end(tmp_path, monkeypatch):
    real = httpx.AsyncClient
    monkeypatch.setattr(A.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(handler), **k))
    env = {"PROVIDER_BASE_URL": "http://x", "PROVIDER_API_KEY": "secret", "JUDGE_MODEL": "j", "JUDGE_PRICE": "1"}
    for t in ["EMBER", "QUARTZ", "VECTOR"]: env |= {f"MODEL_{t}": t, f"PRICE_{t}": "1"}
    monkeypatch.setattr(A, "provider", A.OpenAICompatibleProvider(env))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    asyncio.run(research.main("collect", 300, 0)); asyncio.run(research.main("collect", 300, 0))
    c = research.db()
    rows = [{"case_id": i, "label": l, "source": s, "x": ml.features(p, k, t, r, ms, n)} for i, l, s, p, k, t, r, ms, n in
            c.execute("select case_id,label,source,prompt,category,tier,response,latency_ms,tokens from inference")]
    assert len(rows) == 900  # second run added nothing
    ml.train(rows, False, tmp_path / "m.joblib")
    monkeypatch.setattr(A, "risk", ml.Predictor(tmp_path / "m.joblib"))
    asyncio.run(research.main("bench", 50, 0))
    config, summary = c.execute("select config,summary from runs where summary!='null'").fetchone()
    assert set(json.loads(summary)) == {"cheapest_first", "strongest_first", "adaptive"} and "secret" not in config
    assert A.benchmarks()[0]["summary"]
