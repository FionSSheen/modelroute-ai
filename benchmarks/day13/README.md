# ModelRoute AI · Day 13

## Can the router choose the intended model tier?

Run a small, repeatable experiment on your own FastAPI backend. This exercise measures routing decisions, mock request times and cache behaviour. The model replies are simulated. Only your run in Codespaces will measure how your version behaves.

**Plan for one study session.** Allow 10 minutes to install and check, 5 minutes to run, 20 minutes to inspect the results and 10 minutes to explain the experiment in your own words.

## 1. Put the files in your Codespace

1. Open your existing ModelRoute AI Codespace. The top folder in Explorer contains `backend`, `frontend`, `tests` and `benchmarks`.
2. Drop the downloaded ZIP onto the top project folder, alongside `requirements.txt`. Keep the original file name. If the browser opens the archive on your laptop, return to the Codespace and drag the ZIP into Explorer.
3. Choose **Terminal → New Terminal**. Leave any FastAPI or Streamlit terminals alone. The commands below go into the new Bash terminal, one line at a time.

```bash
cd /workspaces/modelroute-ai
source .venv/bin/activate
ls backend/main.py modelroute-day13.zip
unzip -n modelroute-day13.zip
```

Both names should appear after the `ls` command. The archive contains one new subfolder under `benchmarks`. The `-n` option skips files that already exist. If the project has a different folder name, use `cd "$(git rev-parse --show-toplevel)"` from inside the repository instead.

This exercise uses the Python environment from Day 12, including FastAPI, TestClient and Pytest. No new package installation, model download, API key, hosted inference, server port or payment setup is needed. No changes to the backend, frontend, database schema, root .gitignore or dependency lock file are needed.

## 2. Test the new code

```bash
python -m pytest -q benchmarks/day13
```

Look for **15 passed**. These tests use a small local FastAPI example to check the benchmark independently. Dependency warnings may also appear. A line marked FAILED or ERROR needs attention.

## 3. Check your actual backend

```bash
python -m benchmarks.day13 check
```

A compatible project prints the following lines.

```text
PASS  72 tuning + 54 held-out prompts
PASS  mock-fast, mock-advanced, auto
PASS  cache miss -> exact hit with zero provider attempts
Temporary benchmark database removed.
```

This imports `backend.main.app` and passes requests to your FastAPI routes inside the Python process. It checks your two mock providers and compares an automatic selection with the decision from `/route`. A separate question is sent twice to test the cache. On the second request the backend should reuse the stored answer with no provider attempts, tokens or estimated cost.

The benchmark runs as a separate Python process, sets mock mode, gives SQLite a temporary folder and blocks Python socket connections and SQLite connections outside that folder. The temporary folder is removed at exit. The checks protect against accidental calls and writes in the expected Python application. They are not a security sandbox for arbitrary third-party code.

## 4. Run the comparison

After the check passes, run the following once.

```bash
python -m benchmarks.day13 run
```

The command repeats the checks, then prints progress every ten prompts. Allow a few minutes with the original mock delays. Let the terminal finish. No Uvicorn or Streamlit server is required.

| Stage | Inputs | What happens |
|---|---|---|
| Tuning | 72 prompts | Both mock models are tried on every prompt for 144 calls. |
| Evaluation | 54 different prompts | Five policies each see every prompt for 270 calls. |
| Cache check | 4 groups | Four related requests per group test 16 cache behaviours. |

There are 430 measured generation requests plus five preflight requests. The separate classification calls are excluded from that total. The application records test requests in the temporary database. You should see no new benchmark traffic on the normal dashboard.

## 5. Read the report

Open **benchmarks → day13 → results → newest timestamp → report.md** in Explorer. Use **Ctrl+Shift+V** for a Markdown preview if desired. Every run gets a fresh UTC timestamp.

| File | What you can learn |
|---|---|
| report.md | Compare policy speeds and matches. Check where the classifier struggled and look for cache warnings. |
| comparison.csv | Review model counts, failure counts, mean, median and p95 latency, tokens and estimated cost by policy. |
| requests.csv | Trace a held-out case by ID, including which model was selected first and which one replied. |
| tuning_trials.csv | Review the paired examples that were allowed to influence profile decisions. |
| profile.csv | Inspect observed task and complexity groups, support counts, direct successes, match counts, medians and chosen tiers. |
| cache_checks.csv | Examine the 16 cache probes, including changed meanings. |
| metadata.json | Check the run time, seed, Python version, input fingerprints and data-quality flags. |

The exported trial logs contain case IDs and metrics. Full response text, raw provider errors and input prompts are left out. The original synthetic dataset is included with the source.

### Understand the five policies

| Policy | Decision |
|---|---|
| fast_only | Always requests mock-fast. |
| advanced_only | Always requests mock-advanced. |
| random | Chooses one of the two with a fixed random seed of 42. |
| auto | Lets your existing automatic routing code choose. |
| profile | Uses observations from the tuning prompts, then defers to auto when the evidence is weak. |

The runner first calls `/route` to get each prompt's predicted task and difficulty. Both models then handle each tuning prompt. For each pair of predicted labels, the profile ranks models by the number of directly successful target matches. More direct successes break a tie, followed by lower median request time. A fallback does not give the failed primary credit. Fewer than three paired examples, no direct successes or an unresolved tie cause the profile to defer to the built-in router.

For example, suppose four tuning prompts were predicted as medium coding tasks. Three asked for the fast tier and one for the advanced tier. If both models succeed directly on every call, the profile selects fast for this group. A new evaluation prompt receives that choice using only the classifier's prediction. The evaluation target is consulted after generation for scoring. This profile is an experiment and leaves the application's routing rules unchanged.

### Read the numbers carefully

- **Task match** asks how often the classifier predicts the labelled topic. **Complexity match** asks the same question about difficulty. Both count each held-out prompt once.
- **Match %** counts successful requests served by the suggested model divided by all requests for that policy. If the first model fails and another replies, the serving model determines this score. The CSV also shows the initial selection match.
- **Mean** is the average successful request time. **p95** is the nearest-rank 95th percentile. For 54 successful calls it is the 52nd fastest time. It helps you notice slow requests that the average can hide.
- **Timing** covers the in-process POST to `/generate`, including the backend's own work. It excludes the extra prediction lookup, external network and dashboard. The runner shuffles prompt and policy order. The seed makes the random choices reproducible. Measured times still vary.
- **Failed calls** count against target agreement. Latencies, tokens and estimated cost totals use successful calls only. Review failures before comparing speeds.
- **Cache checks** are separate from the five cold policies. The repeat should be an exact hit. A paraphrase may or may not match. A change such as 20 pages becoming 21 pages needs a fresh answer. Investigate any hit on a changed meaning. Four groups cannot establish a general hit rate.
- **Cost and quality** require careful claims. The mock providers supply simulated token counts and estimated costs. This run uses zero hosted API calls. A zero cost baseline gives no meaningful percentage savings. No answer-quality metric is produced from mock echoes.

## 6. Learn the dataset

There are 126 original synthetic prompts across general questions, coding, mathematics, summarization, translation and reasoning. These six category names follow the existing project classifier. Extraction is outside this version's labelled classes. Each task has 12 tuning prompts and 9 evaluation prompts, divided equally among simple, medium and complex.

Each row has an ID, a prompt, a task label, a complexity label, a suggested model and a reference answer or review note. The reference may give one of several acceptable answers. The suggested tier expresses a design preference. No model capabilities were measured when labelling the prompts. Single-step tasks favour fast. Multi-step constraints favour advanced. Medium tasks include both, based on how much checking the answer needs.

The runner checks for duplicate IDs, normalized duplicate prompts, invalid labels and missing rows. Similar ideas may still occur in different prompts. The holdout is small and synthetic. Use it as an initial check. Real user traffic may differ. Study tuning errors when changing rules. If you design new rules around specific held-out errors, gather a new untouched test set before reporting a fresh improvement.

## 7. Save your work

Review the files in Git after checking the results. These commands stage only the new benchmark folder. The local results are ignored. Keep the ZIP out of your commit.

```bash
git add benchmarks/day13
git diff --cached --name-only
```

If the list contains only the intended benchmark files, you can save and push them to your existing branch.

```bash
git commit -m "Add offline model routing benchmark and cache checks"
git push
```

## Troubleshooting

| Message or symptom | What to do |
|---|---|
| Cannot find the ZIP | Check `pwd` and `ls *.zip`. Move the archive to the repository root or rename it if your browser added a number. |
| unzip command missing | For the first extraction into a new folder, use `python -m zipfile -e modelroute-day13.zip .` from the project root. |
| No module named benchmarks.day13 | Check that `ls benchmarks/day13/__main__.py` works from the project root. Avoid a nested benchmarks/benchmarks folder. |
| Missing pytest or fastapi | Run `source .venv/bin/activate` and `python -m pip show pytest fastapi`. If the project environment was rebuilt, restore the existing project dependencies with `python -m pip install -r requirements-lock.txt`. |
| Mock check stopped, missing field, or unexpected cache state | Keep mock mode and the isolation guards intact. Review the last error against the Day 12 response fields. Share a redacted error line only. |
| Database outside the temporary folder | Check whether the database layer honours MODELROUTE_DB_PATH. Keep your usual database intact. |
| Terminal shows warnings | Read the final status. Deprecation warnings may appear even when all tests pass. |
| Interrupted with Ctrl+C | Re-run the check and then the command. It starts a new temporary database. |
| A changed-meaning prompt hit the cache | Document the group number as a potential cache bug. Inspect the prompt pair in experiment.py before drawing conclusions. |

## Code map and interview practice

- `__main__.py` prepares the temporary environment and starts the checks.
- `experiment.py` sends requests to the two FastAPI endpoints and records what happened.
- `scoring.py` validates data, builds the small historical profile and aggregates metrics.
- `report.py` writes CSV, Markdown and JSON files.
- `test_benchmark.py` exercises the runner with a minimal test app.

**Why use separate datasets?** Tuning changes model choice. Unseen evaluation prompts test whether those choices generalize.

**Why separate cache experiments?** If the first policy warms the cache for later policies, the order of the experiment can decide which policy looks fastest.

**Does higher tier agreement prove better answers?** No. It shows agreement with the routing rubric. Answer quality needs independent checks against acceptable answers.

**How would you present this in an interview?** Describe the 126 labelled prompts, the five controlled routing policies and the separate cache checks. Quote only results from your run and identify the mock environment.
