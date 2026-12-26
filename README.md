# ProofRoute

An inference router that picks a model within cost and latency limits, checks answers, and escalates or withholds when it can't trust them.

It runs in two modes. **Simulation** (default) needs no keys and calls no models. **Live** calls real models through any OpenAI-compatible API.

## Layout
    frontend/   React, TypeScript, Vite, Three.js UI and its routing tests
    backend/    FastAPI router, ML predictor, benchmark runner and pytest suite
    shared/     price table and parity cases used by both

## Quick start (simulation)
Tested with Node 22 and Python 3.12.

    cd frontend
    npm ci
    npm run dev          # http://localhost:5173

To route through the backend, in a second terminal:

    cd backend
    python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app:app --port 8000

Then start the frontend with `VITE_API_URL=http://localhost:8000 npm run dev`.
On PowerShell: `$env:VITE_API_URL="http://localhost:8000"; npm run dev`.

A full-screen boot animation (`frontend/src/LoadingSplash.tsx`) plays once per page load for 8 seconds, followed by a scroll-driven introduction (`Intro.tsx`, skippable) that leads into the Command Centre. Their values are simulated or demo unless labelled measured.

## Live models
Set these in the backend terminal. The backend does not read `.env` files by itself. Never put keys in a `VITE_*` variable, which is public.

| Variable | Meaning |
|---|---|
| `PROVIDER=openai` | turns on live mode |
| `PROVIDER_BASE_URL`, `PROVIDER_API_KEY` | default provider |
| `MODEL_EMBER`, `MODEL_QUARTZ`, `MODEL_VECTOR` | at least three models, cheapest to strongest (`MODEL_ATLAS` optional) |
| `PRICE_<TIER>` | USD per 1M tokens for that model |
| `JUDGE_MODEL`, `JUDGE_PRICE` | verifier, different from the models above; without it nothing is verified |
| `BASE_URL_<TIER>`, `API_KEY_<TIER>` | optional per-model provider (`JUDGE` also works as a tier) |

Optional: `TIMEOUT_S` (30), `MAX_RETRIES` (2), `MAX_TOKENS` (400), `VERIFY_AT` (0.2), `WITHHOLD_AT` (0.7), `RATE_PER_MIN` (30), `ALLOWED_ORIGINS`, `DB_PATH` (`proofroute.db`).

## Train the predictor and benchmark
Run in `backend/`. `collect` and `bench` make paid calls, so start small.

    python research.py collect --n 100    # real answers into SQLite; reruns skip existing rows
    python ml.py                          # writes uncertainty.joblib and report_real.json
    export UNCERTAINTY_MODEL=uncertainty.joblib
    python research.py bench --n 100      # compares three strategies on test-split prompts
    uvicorn app:app --port 8000           # Benchmarks page now shows the run

If `ml.py` says a split needs both classes, collect more rows or include a weaker model.

In Google Colab, upload the project, `%cd backend`, set variables with `os.environ[...]`, and prefix shell commands with `!`.

`python ml.py --synthetic` checks the training code on invented data. Its model is refused in live mode.

## How it works
    test prompts -> models -> SQLite -> random forest + isotonic calibration
                                              |
    request -> router -> model -> predicted uncertainty -> serve, verify, escalate or withhold
                                              |
                       benchmark runs -> GET /benchmarks -> Benchmarks page

- Below `VERIFY_AT`, adaptive routing skips verification. At or above it, the judge checks when limits allow. A failed check escalates. At or above `WITHHOLD_AT`, an answer that can't be checked is withheld.
- Labels come from computed answers: `correct`, `partial` or `incorrect`. The judge verdict is stored but is neither a label nor a feature.
- Data is split by prompt 60/20/20 into train, validation (calibration) and test. The report has AUROC, precision, recall, Brier score and expected calibration error.
- Strategies: cheapest-first, strongest-first and adaptive. Measures: quality, cost per request and per correct answer, P50/P95 latency, failures and verification overhead.

API: `POST /generate`, `POST /predict` (needs a trained model), `GET /benchmarks`. Costs in `/generate` are USD per 1,000 requests; benchmark costs are USD per request.

## Tests
    cd frontend && npm test && npm run build
    cd backend && python -m pytest

Backend tests use fake providers, so they need no keys and say nothing about model quality.

## Current status and limits
- No real-model benchmark or training run has been done yet.
- Test prompts are computable tasks only (multiplication, sum and product, string reversal, sorting, counting), so don't trust the predictor on open-ended questions.
- Stored training rows exclude judge cost, and retried calls may be billed more than recorded.
- A judge verdict is a model's opinion, not proof.
- There is no authentication, and the rate limit is per process. Don't host the API publicly.
- The page header says "Simulated data" even when real benchmark results are shown.
