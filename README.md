# ModelRoute AI

**[Open Studio Demo](https://fionssheen.github.io/modelroute-ai/studio/)** — Try browser-based model routing and sample answers without installing anything. No live AI calls.

A Python gateway that chooses between two model tiers, explains its choice and records the outcome. Run the complete demo without a provider account. Offline providers echo prompts with simulated delays. Hosted generation requires separate setup.

## Run in GitHub Codespaces

Use Python 3.12 on Linux. Extract the ZIP into a fresh folder. In the terminal, enter the folder containing this README and run

```bash
bash start.sh
```

The script creates a local .venv if needed, installs pinned packages, forces mock mode, and starts FastAPI and Streamlit. The first install needs internet. In the Ports panel open **8501** and keep both ports private. The API docs are on port 8000 at /docs. Stop both services with Ctrl+C. If a port is occupied, stop the previous servers first.

## Two-minute demo

1. Open AI Playground and choose Automatic with balanced routing.
2. Enter “What is RAM?” and preview the route. Expect mock-fast without a generation.
3. Replace it with “Design a distributed AI architecture” and preview again. Expect mock-advanced.
4. Enable caching, press Generate Response twice and inspect Execution Details. The second call should have zero attempts.
5. Open Cache Analytics, Request History and Model Comparison. Generate a simple prompt as well to compare both tiers.

## Architecture

```mermaid
flowchart TD
  A[Streamlit or API client] --> B[FastAPI validation]
  B --> C[Task and complexity rules]
  C --> D{Preview only?}
  D -->|Yes| E[Route explanation]
  D -->|No| F{Cache hit?}
  F -->|No| G[Mock or Groq provider]
  G -->|Failure| H[Retry or alternate tier]
  H -->|Success| I[Log metrics]
  G -->|Success| I
  F -->|Yes| I
  I --> J[SQLite analytics]
  I --> K[Response]
```

## API example

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","prompt":"Explain recursion","policy":"balanced","use_cache":false,"allow_fallback":true}'
```

Send the same body to POST /route for a preview. Always pass model explicitly. For backwards compatibility, /generate defaults to mock-fast while /route defaults to auto. Policies fast and advanced override balanced selection when model is auto. Manual IDs from GET /models override policy. Disable fallback to keep calls on the chosen tier. A retryable error can still trigger one retry per tier. A failed request returns 503 after exhausting attempts. GET /logs and analytics summarize successful requests only. Execution latency includes retries and fallback.

## Optional hosted validation

Keep the demo offline for a zero-spend workflow. Live calls send prompts to Groq and may incur charges. Confirm access, quota and model IDs in your account first. The names in .env.example are inherited defaults. Keep credentials private.

1. Stop the demo and copy .env.example to .env only if you do not already have one. Set ENABLE_LIVE_MODELS=true and provide GROQ_API_KEY privately. Use distinct accessible model IDs.
2. Optionally set both input and output USD rates per million tokens for each tier. Unpriced calls contribute zero to totals. Estimates omit fees and failed attempts.
3. Run `.venv/bin/python live_check.py --send` to request one short reply per model, stopping on failure. Without --send this sends nothing.
4. Run `.venv/bin/python main.py` for the configured app. Check the hosted warning in the playground. The /live/status flag only indicates configuration. It cannot confirm account access.

## Privacy and deployment

This is a private single-user demo. Optional MODELROUTE_API_KEY protects API routes except /health using X-API-Key. The launcher passes it to the dashboard server. Anyone with dashboard access can use the gateway. Keep the dashboard private. Cache is off by default. Enabling it stores prompts and answers in SQLite with a one-hour reuse window. Expired rows are removed on lookup or statistics access. DELETE /cache clears entries and cache counters. Request history stores metadata. Do not commit .env, database files or credentials.

For a local container demo run `docker compose up --build`. The compose file binds the UI to 127.0.0.1:8501 and stores SQLite data in a named volume. Stop with `docker compose down`. Before public hosting add user authentication, per-user storage isolation, HTTPS, usage limits and monitoring.

## Verification

After setup, activate the environment with `source .venv/bin/activate` and run

```bash
python -m pytest -q
python dashboard_check.py
python -m benchmarks.day14.compare
python -m benchmarks.day13 check
python -m benchmarks.day13 run
```

The last command performs the longer five-policy offline experiment. The Day 14 comparison uses frozen per-row predictions from the uploaded source and verifies dataset hashes. It works without Git tags. See RESULTS.md and INTERVIEW.md. The GitHub Actions workflow repeats checks and builds the container on push or pull request once installed in a repository.

## Quota update (supersedes earlier hosted instructions)
Read QUOTA.md first. Hosted retries and fallback are disabled. Use bash automate.sh for offline verification. The local cap covers this database only. Historical benchmark folders are excluded from this source export.
