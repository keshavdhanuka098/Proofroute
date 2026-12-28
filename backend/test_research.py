import asyncio, httpx, pytest
import app as A, ml, research
from test_app import Fake, body

def test_grade():
    assert research.grade("ANSWER: 3; 2", ["3", "2"]) == "correct"
    assert research.grade("ANSWER: 3; 9", ["3", "2"]) == "partial"
    assert research.grade("3", ["3"]) == "incorrect"

def test_train_is_labelled_and_blocked_live(tmp_path):
    out = tmp_path / "m.joblib"
    assert ml.train(ml.synthetic_rows(), True, out)["data_source"] == "synthetic"
    with pytest.raises(ValueError): ml.Predictor(out)
    assert 0 <= ml.Predictor(out, True)("q", "general", "ember", "a", 1, 1) <= 1
    with pytest.raises(SystemExit): ml.train(ml.synthetic_rows(), False, out)

def run(u, verdicts, **kw):
    kw = dict(strict=False, check_first=False) | kw
    return asyncio.run(A.orchestrate(Fake(verdicts), body(**kw), risk=lambda *a: u))

def test_low_risk_skips_verification():
    r = run(0.05, [])
    assert r["served"] and not r["verified"] and r["verify_cost"] == 0
def test_medium_risk_verifies_then_escalates():
    r = run(0.5, [False, True])
    assert r["verified"] and len(r["attempts"]) == 2
def test_high_risk_unverifiable_is_withheld():
    assert not run(0.9, [], max_cost_usd_per_1k=0.45, tiers=["ember"])["served"]

def test_adapter_retries(monkeypatch):
    calls = []
    def handler(req):
        calls.append(1)
        if len(calls) == 1: return httpx.Response(503)
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}], "usage": {"total_tokens": 5}})
    real = httpx.AsyncClient
    monkeypatch.setattr(A.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(handler), **k))
    p = A.OpenAICompatibleProvider({"PROVIDER_BASE_URL": "http://x", "PROVIDER_API_KEY": "k", "MODEL_EMBER": "m", "PRICE_EMBER": "1"})
    assert asyncio.run(p.generate("ember", "q")).text == "hi" and len(calls) == 2
