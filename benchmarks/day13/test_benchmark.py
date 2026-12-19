"""These tests use a small FastAPI test double and never start the real backend."""

import csv
import json
import random
import subprocess
import sys
from collections import Counter

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from .experiment import ContractError, check, evaluate, predict, request, run
from .report import save
from .scoring import (
    ADVANCED,
    FAST,
    HERE,
    MODELS,
    POLICIES,
    SEED,
    choose,
    fit_profile,
    load_cases,
    p95,
    summarize,
)


@pytest.fixture
def client():
    app = FastAPI()
    cache = set()

    @app.post("/route")
    def route(body: dict):
        return {
            "selected_model": "external" if body["prompt"] == "unsafe-choice" else FAST,
            "task_type": "general",
            "complexity": "simple",
        }

    @app.post("/generate")
    def generate(body: dict):
        prompt = body["prompt"]
        if prompt == "failure":
            return JSONResponse(
                status_code=503, content={"detail": "do not log raw failures"}
            )
        model = FAST if body["model"] == "auto" else body["model"]
        hit = body["use_cache"] and (model, prompt) in cache
        kind = "exact" if hit else ("miss" if body["use_cache"] else "disabled")
        if body["use_cache"]:
            cache.add((model, prompt))
        fallback = prompt == "fallback"
        return {
            "status": "success",
            "mode": "mock" if prompt != "wrong-mode" else "other",
            "selected_model": ADVANCED if fallback else model,
            "estimated_cost": 0,
            "input_tokens": 0 if hit else 2,
            "output_tokens": 0 if hit else 3,
            "response": "private raw reply",
            "prompt": prompt,
            "cache": {"hit": hit, "type": kind},
            "execution": {
                "original_model": model,
                "fallback_used": fallback,
                "total_attempts": 0 if hit else 1,
            },
        }

    with TestClient(app) as session:
        yield session


def test_balanced_and_separate():
    tune, holdout = load_cases()
    assert (len(tune), len(holdout)) == (72, 54)
    assert not {r.id for r in tune} & {r.id for r in holdout}
    for rows, n in ((tune, 4), (holdout, 3)):
        groups = Counter((c.task_type, c.complexity) for c in rows)
        assert len(groups) == 18 and set(groups.values()) == {n}


def test_reject_cross_split_duplicate(tmp_path):
    tune, holdout = load_cases()
    for name in ("tune.csv", "holdout.csv"):
        text = (HERE / name).read_text(encoding="utf-8")
        (tmp_path / name).write_text(
            text.replace(holdout[0].prompt, tune[0].prompt.upper()), encoding="utf-8"
        )
    with pytest.raises(ValueError, match="Duplicate prompt"):
        load_cases(tmp_path)


def test_held_out_rows_are_forbidden_during_fit():
    with pytest.raises(ValueError, match="tuning"):
        fit_profile([{"id": "H001", "policy": "fast_only"}])


def trials(targets):
    return [
        {
            "id": f"T{i:03d}",
            "policy": policy,
            "predicted_task": "coding",
            "predicted_complexity": "medium",
            "ok": True,
            "served_model": model,
            "served_match": target == model,
            "elapsed_ms": latency,
        }
        for i, target in enumerate(targets, 1)
        for model, policy, latency in [
            (FAST, "fast_only", 100),
            (ADVANCED, "advanced_only", 300),
        ]
    ]


def test_fit_needs_paired_trials():
    with pytest.raises(ValueError, match="both models"):
        fit_profile(trials([FAST, FAST, FAST])[:-1])


def test_fit_prefers_match_then_latency():
    group = ("coding", "medium")
    assert fit_profile(trials([FAST, ADVANCED, ADVANCED]))[0][group] == ADVANCED
    assert fit_profile(trials([FAST, ADVANCED, FAST, ADVANCED]))[0][group] == FAST


def test_profile_defers_when_evidence_is_sparse():
    profile, _ = fit_profile(trials([FAST, FAST]))
    assert not profile
    prediction = {"task_type": "coding", "complexity": "medium"}
    assert choose("profile", prediction, profile, random.Random(SEED)) == "auto"


def test_random_is_reproducible():
    def draw():
        rng = random.Random(SEED)
        return [choose("random", {}, {}, rng) for _ in range(25)]

    assert draw() == draw()
    assert set(draw()) == set(MODELS)


def test_nearest_rank_and_missing_values():
    assert p95(range(1, 21)) == 19
    assert p95([]) is None
    assert p95([3]) == 3


def test_preflight(client):
    check(client, load_cases()[0])


def test_reject_unapproved_model_and_mode(client):
    with pytest.raises(ContractError):
        predict(client, "unsafe-choice")
    with pytest.raises(ContractError):
        request(client, "hello", "unknown")
    with pytest.raises(ContractError):
        request(client, "wrong-mode", FAST)


def test_record_fallback_and_failure(client):
    result = request(client, "fallback", FAST)
    assert (
        result["fallback"]
        and result["original_model"] == FAST
        and result["served_model"] == ADVANCED
    )
    failure = request(client, "failure", FAST)
    assert (
        not failure["ok"]
        and failure["http"] == 503
        and failure["estimated_cost"] is None
    )
    assert "do not log" not in str(failure)


def test_failed_requests_do_not_look_fast(client):
    row = request(client, "failure", FAST)
    row.update(policy="fast_only", served_match=False, selection_match=False)
    summary = summarize([row])[0]
    assert summary["failures"] == 1 and summary["mean_ms"] is None
    assert summary["served_match_pct"] == 0 and summary["p95_ms"] is None


def test_full_run_and_private_exports(client, tmp_path):
    tune, holdout = load_cases()
    training, evidence, rows, cache = run(client, tune, holdout)
    assert len(training) == 144 and len(rows) == 270 and len(cache) == 16
    assert {r["id"] for r in training} == {case.id for case in tune}
    assert Counter((r["id"], r["policy"]) for r in rows) == Counter(
        (c.id, p) for c in holdout for p in POLICIES
    )
    assert all(not r["hit"] for r in training + rows)
    assert all(r["hit"] for r in cache if r["kind"] == "repeat")
    changed = next(r for r in cache if r["kind"] == "changed")
    changed.update(hit=True, cache_type="semantic")
    report = save(training, evidence, rows, cache, tmp_path)
    assert "Possible incorrect cache reuse" in report.read_text(encoding="utf-8")
    metadata = json.loads((report.parent / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["answer_quality"] is None and metadata["changed_meaning_hits"] == 1
    with (report.parent / "comparison.csv").open(encoding="utf-8") as file:
        assert len(list(csv.DictReader(file))) == 5
    for path in report.parent.iterdir():
        content = path.read_text(encoding="utf-8")
        assert holdout[0].prompt not in content and "private raw reply" not in content


def test_scheduling_does_not_depend_on_answer_keys(client):
    from dataclasses import replace

    cases = load_cases()[1][:3]
    changed = [
        replace(c, task_type="coding", target_model=ADVANCED, reference="other")
        for c in cases
    ]

    def decisions(items):
        return [
            (r["id"], r["requested"])
            for r in evaluate(client, items, POLICIES, {}, SEED)
        ]

    assert decisions(cases) == decisions(changed)


def test_isolation_guards_run_in_separate_process(tmp_path):
    # A synthetic audit event exercises the network check without making any connection.
    program = """
import os, sys, sqlite3
from pathlib import Path
from benchmarks.day13.__main__ import protect
folder=Path(sys.argv[1]).resolve()
protect(folder)
assert os.environ['ENABLE_LIVE_MODELS']=='false'
sqlite3.connect(os.environ['MODELROUTE_DB_PATH']).close()
for operation in [lambda: sqlite3.connect(str(folder.parent / 'outside.db')),
                  lambda: sys.audit('socket.connect', None, None)]:
    try:
        operation()
    except PermissionError:
        continue
    raise AssertionError('Isolation check failed')
"""
    folder = tmp_path / "isolated"
    folder.mkdir()
    subprocess.run(
        [sys.executable, "-c", program, str(folder)], cwd=HERE.parents[1], check=True
    )
    assert (folder / "bench.db").exists() and not (tmp_path / "outside.db").exists()
