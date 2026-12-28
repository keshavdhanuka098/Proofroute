import asyncio, json
from pathlib import Path
import pytest, httpx
from fastapi.testclient import TestClient
from app import Body, OpenAICompatibleProvider, Reply, Sim, SimulatedProvider, app, orchestrate

CASES = json.loads((Path(__file__).parent.parent / "shared" / "parity.json").read_text())

def body(**kw):
    return Body(**(dict(prompt="q", tiers=["ember", "quartz", "vector", "atlas"], max_cost_usd_per_1k=100, max_latency_ms=5000, strict=True) | kw))

@pytest.mark.parametrize("c", CASES, ids=[c["name"] for c in CASES])
def test_parity_with_frontend(c):
    b = body(max_cost_usd_per_1k=c["max_cost"], max_latency_ms=c["max_latency"], strict=c["strict"], check_first=c["check_first"])
    r = asyncio.run(orchestrate(SimulatedProvider(Sim(verdicts=c["verdicts"])), b))
    assert [a["model"] for a in r["attempts"]] == c["called"]
    assert r["cost_usd_per_1k"] == pytest.approx(c["cost"])
    assert (r["served"], r["verified"]) == (c["served"], c["verified"])
    if r["served"] and not r["verified"]:
        assert r["label"].startswith("Served") and "Verified" not in r["label"]

class Fake(SimulatedProvider):
    def __init__(self, verdicts, delay=0, broken=()):
        super().__init__(Sim(verdicts=verdicts))
        self.mode, self.delay, self.broken = "live", delay, broken
    def expected_ms(self, tier): return 0
    async def generate(self, tier, prompt):
        await asyncio.sleep(self.delay)
        if tier in self.broken: raise httpx.ConnectError("down")
        return await super().generate(tier, prompt)

def test_latency_timeout_withholds():
    assert not asyncio.run(orchestrate(Fake([True], delay=0.1), body(max_latency_ms=20)))["served"]

def test_provider_error_falls_back():
    r = asyncio.run(orchestrate(Fake([True], broken=("ember",)), body()))
    assert r["verified"] and r["attempts"][-1]["model"] == "quartz"

def test_live_prices_use_per_1k_units():
    env = {"PROVIDER_BASE_URL": "http://x", "PROVIDER_API_KEY": "k"} | {f"{k}_{t}": v for t in ["EMBER", "QUARTZ", "VECTOR", "ATLAS"] for k, v in [("MODEL", t), ("PRICE", "1")]}
    # 600 bounded tokens at $1 per 1M tokens = $0.0006 per request = $0.60 per 1,000
    assert OpenAICompatibleProvider(env).worst_cost("ember", "") == pytest.approx(0.6)

def test_http_contract():
    client = TestClient(app)
    base = {"prompt": "hi", "tiers": ["ember"], "max_latency_ms": 500, "strict": True}
    r = client.post("/generate", json=base | {"max_cost_usd_per_1k": 1}).json()
    assert r["mode"] == "simulated" and not r["served"] and not r["verified"]
    assert client.post("/generate", json=base | {"max_cost": 1}).status_code == 422
