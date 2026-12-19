# Verification results

Python 3.12 on Linux. The uploaded source passed 136 tests. The updated project passed 146 tests with one dependency deprecation warning from Starlette TestClient about httpx. The pinned environment passed pip check. The launcher served both ports, returned a mock response over HTTP and shut down cleanly. The Streamlit AppTest smoke check exercised all six pages, route preview and a cache miss followed by an exact hit.

## Routing agreement

| Dataset | Metric | Uploaded | Updated |
|---|---|---:|---:|
| Day 14 | Task | 41/54 | 48/54 |
| Day 14 | Complexity | 31/54 | 44/54 |
| Day 14 | Model | 42/54 | 53/54 |
| Day 13 | Task | 37/54 | 40/54 |
| Day 13 | Complexity | 38/54 | 39/54 |
| Day 13 | Model | 46/54 | 47/54 |

Day 14 examples informed rule changes. Treat 98.15% as a development result. The separate Day 13 set improved from 85.19% to 87.04%. Both are small, previously used datasets. The target is a human-defined tier preference. New independent prompts and graded live responses are needed to assess answer quality. Reasoning classification on Day 13 remains weak at 3/9.

## Five-policy run

Each policy served 54 prompts with cache disabled. All 270 completed. Mean times include the simulated provider delays of 100 and 300 ms.

| Policy | Target match | Mean ms |
|---|---:|---:|
| Fast only | 51.85% | 105.05 |
| Advanced only | 48.15% | 305.00 |
| Random | 44.44% | 186.44 |
| Automatic | 87.04% | 175.12 |
| Profile | 87.04% | 175.45 |

All four exact repeats hit. All four changed requests missed. All four paraphrases missed. The conservative matching guard preserves word order and numbers before TF-IDF comparison. It trades paraphrase coverage for fewer incorrect reuses.

[Full run and per-task results](benchmarks/day13/results/20261219-152227-048913Z/report.md). The earlier results folder is historical. The uploaded source already contained Day 14 improvements over that older report.

Hosted credentials were absent. Provider tests used simulated HTTP responses. No live billing, answer quality or provider latency was measured. Docker was unavailable. The container build, GitHub Actions run and external deployment remain unverified.
