# ProofRoute

`npm install && npm run dev` (build: `npm run build`).

All data is simulated. To connect FastAPI, replace `loadRequests` and `route` in `src/data.ts` with API calls.

## Backend
`cd backend && pip install -r requirements.txt && uvicorn app:app --port 8000`, then run the frontend with `VITE_API_URL=http://localhost:8000`.
Default is simulation. For live models set `PROVIDER=openai`, `PROVIDER_BASE_URL`, `PROVIDER_API_KEY`, `MODEL_EMBER`/`PRICE_EMBER` (and QUARTZ, VECTOR, ATLAS; USD per 1M tokens), plus `JUDGE_MODEL`/`JUDGE_PRICE` using a model that is not one of the four.
The endpoint has no authentication or rate limit: run it locally, not on a public host.
A judge verdict is an independent model's opinion, not proof. Cost bounds rely on the configured prices.

## Tests
`npm test` (routing) and `python -m pytest backend`.

## Cost units
All limits and reported costs are USD per 1,000 requests. Simulation prices live in `shared/models.json`; `shared/parity.json` runs the same budget cases against both routers. Live mode uses your provider prices, so live decisions can differ from simulated ones.
