# Uncertainty routing and real benchmarks

Flow: test set -> research.py collect -> SQLite `inference` -> ml.py -> uncertainty.joblib -> orchestrate() (verify / escalate / withhold) -> research.py bench -> `runs` -> GET /benchmarks -> Benchmark Arena.

## Keys (backend shell only, never VITE_*)
    PROVIDER=openai  PROVIDER_BASE_URL=...  PROVIDER_API_KEY=...
    MODEL_EMBER= PRICE_EMBER=   MODEL_QUARTZ= PRICE_QUARTZ=   MODEL_VECTOR= PRICE_VECTOR=   # cheap to strong, USD per 1M tokens
    JUDGE_MODEL= JUDGE_PRICE=   # not one of the models above
    # optional: BASE_URL_<TIER|JUDGE>, API_KEY_<TIER|JUDGE>, TIMEOUT_S=30, MAX_RETRIES=2, VERIFY_AT=0.2, WITHHOLD_AT=0.7, RATE_PER_MIN=30, DB_PATH

## Run (in backend/, also in Colab: upload the folder, set os.environ, prefix commands with !)
    pip install -r requirements.txt
    python research.py collect --n 400     # paid calls
    python ml.py                           # -> uncertainty.joblib, report_real.json
    UNCERTAINTY_MODEL=uncertainty.joblib python research.py bench --n 400
    UNCERTAINTY_MODEL=uncertainty.joblib uvicorn app:app
    python ml.py --synthetic               # pipeline smoke test only, never loadable live

## Dataset
`inference`: run_id, source, case_id, category, prompt, tier, model, response, latency_ms, tokens, cost_usd (generation only; reruns skip rows already collected), label, verification.
Labels come from computed answers: correct (all values match), partial (some), incorrect (none). The judge verdict is stored but is neither label nor feature.
Splits are by prompt, 60/20/20: train fits a random forest, validation fits isotonic calibration, test is reported. Benchmarks use test prompts only.

## Limits
See report_synthetic.json for the only metrics measured so far; they say nothing about real models.
