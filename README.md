# ModelRoute AI

**An intelligent multi-LLM routing and optimization gateway**

[![Open Studio Demo](https://img.shields.io/badge/Studio-Open%20Demo-8B5CF6?style=for-the-badge)](https://fionssheen.github.io/modelroute-ai/studio/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)

ModelRoute AI is a Python-based gateway that analyses an incoming prompt and selects a **fast or advanced model tier** using task type and complexity. It explains the routing decision, can reuse eligible cached responses, and records execution information for analytics.

The project supports a no-provider, offline demonstration using mock providers. Optional hosted generation is available through Groq when configured locally. The public Studio page is a **static interactive demo**: it previews routing and displays sample answers; it does not send prompts to a live model.

---

## Explore the project

| Experience | What it does |
| --- | --- |
| [Open ModelRoute Studio](https://fionssheen.github.io/modelroute-ai/studio/) | Browser-based visual demo with route previews, worked examples, benchmark information and session history. No installation or live API calls. |
| Local Streamlit dashboard | Full project interface for the mock or configured hosted gateway. |
| FastAPI documentation | Interactive API reference at `/docs` when the local API is running. |

## Why ModelRoute AI?

Applications often use different language models for different kinds of requests. Sending every prompt to a more capable model can add avoidable latency and cost; sending every prompt to a smaller model may not be suitable for demanding tasks.

ModelRoute AI explores a routing layer between an application and its model providers:

- Classifies prompts into task categories.
- Estimates prompt complexity and explains the decision.
- Routes requests to a fast or advanced model tier.
- Supports optional response caching and cache analytics.
- Records model, token, latency and estimated-cost information when available.
- Supports controlled provider usage, with retry/fallback behaviour governed by the configured request policy.

**Important:** the current router uses transparent, rule-based task and complexity signals. It is not a trained machine-learning routing model, and benchmark tier agreement is not the same as answer-quality accuracy.

## Architecture

```mermaid
flowchart TD
    A[Application / Streamlit UI] --> B[FastAPI gateway]
    B --> C[Task classification]
    C --> D[Complexity and routing rules]
    D --> E{Cache enabled and hit?}
    E -->|Yes| F[Return cached response]
    E -->|No| G[Selected model tier]
    G --> H[Mock provider or optional Groq provider]
    H --> I[Retry / fallback when allowed]
    I --> J[Response and execution metrics]
    F --> J
    J --> K[SQLite request history]
    J --> L[Analytics and dashboard]
```

## Key capabilities

- **Automatic routing:** chooses between fast and advanced tiers based on task category, complexity score and demanding requirements.
- **Route preview:** inspect the predicted model and the reason before generating a response.
- **Provider abstraction:** run offline with mock providers or configure hosted Groq models.
- **Response cache:** exact matching and conservative similarity checks help avoid reusing answers when prompt wording, order or numbers differ.
- **Execution visibility:** exposes selected model, attempts, latency, token counts, cache state and estimated cost where the provider reports the required data.
- **Fallback controls:** requests can allow or disable fallback to the alternate tier.
- **SQLite persistence:** stores request metadata and cache data locally.
- **Quota protection:** hosted requests share a local rolling 24-hour call limit and spacing guard.
- **Automated verification:** includes unit tests, dashboard smoke checks and offline routing benchmarks.

## Run locally in GitHub Codespaces

Use **Python 3.12** on Linux. Open the repository in a Codespace, open a terminal at the repository root, and run:

```bash
bash start.sh
```

The launcher creates `.venv` if needed, installs the pinned dependencies from `requirements-lock.txt`, forces offline/mock mode, and starts the FastAPI service and Streamlit dashboard.

1. Wait for the services to start.
2. In the Codespaces **Ports** panel, open port **8501** to use the dashboard.
3. The API runs on port **8000**. Open `/docs` on that port for the interactive API reference.
4. Keep the ports private. Stop the services with `Ctrl+C`.

The first run needs internet access to install Python packages. If a port is already occupied, stop the previous server before restarting.

## Try the routing demo

1. Open the **AI Playground** in the local dashboard.
2. Preview a short prompt such as `What is RAM?`. The mock fast tier should be selected.
3. Preview a more demanding prompt such as `Design a distributed AI architecture`. The advanced tier should be selected.
4. Generate a mock response and inspect the execution details.
5. Enable caching and submit the same prompt again to observe an eligible cache hit.
6. Explore request history, model comparison and cache/usage analytics.

Mock providers are for demonstrating the gateway flow. They do not produce real LLM answers or establish real provider latency.

## API quick start

With the local API running, preview a route:

```bash
curl -X POST http://127.0.0.1:8000/route \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Explain recursion","model":"auto","policy":"balanced"}'
```

Generate a response using the offline mock provider:

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Explain recursion","model":"auto","policy":"balanced","use_cache":true}'
```

Useful endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Health check |
| `GET /models` | List configured model tiers |
| `POST /route` | Preview a routing decision |
| `POST /generate` | Generate a response |
| `GET /live/status` | Show live-provider configuration status |
| `GET /budget` | Show local hosted-call budget usage |
| `GET /logs` | Read recent request history |
| `GET /analytics/overview` | Overview metrics |
| `GET /analytics/models` | Model comparison |
| `GET /analytics/tasks` | Task distribution |
| `GET /analytics/cost` | Cost estimates |
| `GET /analytics/cache` | Cache efficiency |

If `MODELROUTE_API_KEY` is configured, protected API requests require the `X-API-Key` header. The health endpoint remains accessible without it.

## Optional hosted generation (Groq)

The default launcher deliberately forces mock mode. **You do not need an API key to run the offline project or open the public Studio demo.**

To configure hosted generation for a private local test:

1. Stop the offline server.
2. Copy `.env.example` to `.env` if you do not already have a local `.env` file.
3. Set `ENABLE_LIVE_MODELS=true` and add your own `GROQ_API_KEY`.
4. Check that both configured model IDs are available to your provider account.
5. Start the app directly, rather than using `start.sh` (which intentionally forces mock mode):

```bash
.venv/bin/python main.py
```

Hosted calls send prompt content to the provider and may be subject to provider limits or charges. Keep `.env` private and never commit API keys.

The project includes a local rolling hosted-call budget (five attempts per 24 hours by default, configurable downward with `MODELROUTE_DAILY_CALLS`) and a 12-second spacing guard. These local counters are **not** your provider's account quota or billing balance. Read [QUOTA.md](QUOTA.md) before making hosted calls.

For a no-send preview of the fixed quota probes:

```bash
.venv/bin/python quota_check.py
```

Only after checking your provider allowance, an explicit `--send 1` or `--send 5` can run one or up to five fixed probes. Each case is reserved once, including when a request fails. Avoid running repeated live tests.

## Evaluation and verification

The repository's [RESULTS.md](RESULTS.md) records the current offline evaluation and verification details.

### Routing agreement

The updated router's recorded results include:

| Dataset | Updated tier matches | Interpretation |
| --- | ---: | --- |
| Day 14 evaluation | 53 / 54 (98.15%) | Agreement with the dataset's reference tier labels |
| Day 13 held-out set | 47 / 54 (87.04%) | Agreement on a separate 54-prompt set |

These figures measure **routing-tier agreement**, not correctness of generated answers, real-world savings or model quality. The datasets are small and have been used during development; independent prompts and blinded human evaluation are still needed.

### Run checks

Activate the environment and run:

```bash
source .venv/bin/activate
python -m pytest -q
python dashboard_check.py
python -m benchmarks.day14.compare
python -m benchmarks.day13 check
```

For the longer offline five-policy experiment:

```bash
python -m benchmarks.day13 run
```

The benchmark uses mock providers and disables network access. See [RESULTS.md](RESULTS.md) for the recorded measurements and limitations. GitHub Actions runs the repository's offline verification workflow on pushes and pull requests.

## Project documentation

- [Verification results and benchmark notes](RESULTS.md)
- [Quota-safe hosted testing guide](QUOTA.md)
- [Interview explanation and resume wording](INTERVIEW.md)
- [GitHub Actions workflow](.github/workflows/verify.yml)

## Security and limitations

This project is currently intended as a **private, single-user demonstration**, not a production multi-tenant gateway. Anyone who can access the dashboard may be able to use the gateway. Before public deployment, add authentication, per-user data isolation, rate and usage limits, secret management, HTTPS and operational monitoring.

The local SQLite database stores request metadata and, when caching is enabled, prompt/response content. Keep local data private. Do not commit `.env`, API credentials, database files or private probe outputs.

The public Studio page is a static demo and does not connect to your local gateway. The local Streamlit dashboard and FastAPI service are the full application demonstration.

---

**Built as an academic engineering project to explore intelligent model routing, optimization, observability and safe provider integration.**
