"""Run the application's FastAPI endpoints in memory, using mock models only."""

import math
import random
from time import perf_counter

from .scoring import (
    ADVANCED,
    FAST,
    FIXED,
    MODELS,
    POLICIES,
    SEED,
    choose,
    fit_profile,
)

# Each set has an original, a similar request and a change of meaning.
# They are independent probes, excluded from both policy datasets.
PROBES = (
    (
        "Calculate the total number of pages in 8 notebooks with 20 pages each.",
        "Calculate the total number of pages in 8 notebooks with 20 pages each please.",
        "Calculate the total number of pages in 8 notebooks with 21 pages each.",
    ),
    (
        "Translate the sentence 'The blue gate is open today' into Spanish.",
        "Please translate the sentence 'The blue gate is open today' into Spanish.",
        "Translate the sentence 'The blue gate is closed today' into Spanish.",
    ),
    (
        "Write a Python function that returns the smallest integer in a nonempty list.",
        "Write a Python function to return the smallest integer in a nonempty list.",
        "Write a Python function that returns the largest integer in a nonempty list.",
    ),
    (
        "What is the capital city of the country of France in Europe?",
        "What is the capital city of France in Europe?",
        "What is the capital city of the country of Italy in Europe?",
    ),
)


class ContractError(RuntimeError):
    """Stop if assumptions about the local app are no longer true."""


def allowed(model):
    if model not in MODELS:
        raise ContractError("The backend selected a non-mock model. Stopping.")
    return model


def predict(client, prompt):
    response = client.post(
        "/route", json={"prompt": prompt, "model": "auto", "use_cache": False}
    )
    if response.status_code != 200:
        raise ContractError(f"/route returned HTTP {response.status_code}")
    data = response.json()
    allowed(data["selected_model"])
    if not data["task_type"] or not data["complexity"]:
        raise ContractError("Missing task type or complexity")
    return data


def request(client, prompt, model, cache=False):
    if model != "auto":
        allowed(model)
    start = perf_counter()
    response = client.post(
        "/generate", json={"prompt": prompt, "model": model, "use_cache": cache}
    )
    elapsed = round((perf_counter() - start) * 1000, 3)
    if response.status_code in (429, 500, 502, 503, 504):
        return {
            "ok": False,
            "http": response.status_code,
            "elapsed_ms": elapsed,
            "original_model": "",
            "served_model": "",
            "fallback": False,
            "input_tokens": None,
            "output_tokens": None,
            "estimated_cost": None,
            "cache_type": "",
            "hit": False,
            "attempts": None,
        }
    if response.status_code != 200:
        raise ContractError(
            f"/generate returned HTTP {response.status_code}. Check the API schema."
        )
    data = response.json()
    if data["mode"] != "mock" or data["status"] != "success":
        raise ContractError("Expected a successful mock response")
    served = allowed(data["selected_model"])
    execution, info = data["execution"], data["cache"]
    original = allowed(execution["original_model"])
    if model != "auto" and original != model:
        raise ContractError("Manual model selection changed unexpectedly")
    if not cache and (info["hit"] or info["type"] != "disabled"):
        raise ContractError("A cold trial used the cache")
    if cache and (
        info["type"] not in ("miss", "exact", "semantic")
        or info["hit"] != (info["type"] != "miss")
    ):
        raise ContractError("Unexpected cache state")
    cost = float(data["estimated_cost"])
    counts = [data["input_tokens"], data["output_tokens"], execution["total_attempts"]]
    if (
        any(type(n) is not int or n < 0 for n in counts)
        or not math.isfinite(cost)
        or cost < 0
    ):
        raise ContractError("Invalid token, attempt or estimated cost value")
    return {
        "ok": True,
        "http": 200,
        "elapsed_ms": elapsed,
        "original_model": original,
        "served_model": served,
        "fallback": execution["fallback_used"],
        "input_tokens": counts[0],
        "output_tokens": counts[1],
        "estimated_cost": cost,
        "cache_type": info["type"],
        "hit": info["hit"],
        "attempts": counts[2],
    }


def check(client, tuning):
    """Check the app without sending it any held-out prompts."""
    prompt = tuning[0].prompt
    prediction = predict(client, prompt)
    for model in (FAST, ADVANCED, "auto"):
        row = request(client, prompt, model)
        expected = prediction["selected_model"] if model == "auto" else model
        if not row["ok"] or row["served_model"] != expected or row["fallback"]:
            raise ContractError(
                f"Mock generation check failed for {model} (HTTP {row['http']})"
            )
    probe = "Name the day immediately before Friday in English."
    first, second = [request(client, probe, FAST, True) for _ in range(2)]
    if (
        first["cache_type"] != "miss"
        or second["cache_type"] != "exact"
        or not second["hit"]
        or second["attempts"] != 0
        or second["input_tokens"] != 0
        or second["output_tokens"] != 0
        or second["estimated_cost"] != 0
    ):
        raise ContractError(
            "The exact repeat must be a cache hit with zero attempts, tokens and cost"
        )
    print("PASS  mock-fast, mock-advanced, auto")
    print("PASS  cache miss -> exact hit with zero provider attempts")


def evaluate(client, cases, policies, profile, seed):
    scheduler = random.Random(seed)
    chooser = random.Random(SEED)
    order = list(cases)
    scheduler.shuffle(order)
    rows = []
    for index, case in enumerate(order, 1):
        prediction = predict(client, case.prompt)
        policy_order = list(policies)
        scheduler.shuffle(policy_order)
        for policy in policy_order:
            # Select the model and collect the response before using any reference labels.
            requested = choose(policy, prediction, profile, chooser)
            result = request(client, case.prompt, requested)
            if (
                requested == "auto"
                and result["ok"]
                and result["original_model"] != prediction["selected_model"]
            ):
                raise ContractError(
                    "The /route and /generate endpoints disagree on the initial model"
                )
            rows.append(
                dict(
                    id=case.id,
                    policy=policy,
                    requested=requested,
                    predicted_task=prediction["task_type"],
                    predicted_complexity=prediction["complexity"],
                    expected_task=case.task_type,
                    expected_complexity=case.complexity,
                    target_model=case.target_model,
                    task_match=prediction["task_type"] == case.task_type,
                    complexity_match=prediction["complexity"] == case.complexity,
                    selection_match=result["ok"]
                    and result["original_model"] == case.target_model,
                    served_match=result["ok"]
                    and result["served_model"] == case.target_model,
                    **result,
                )
            )
        if index % 10 == 0 or index == len(order):
            print(f"  {index}/{len(order)} prompts", flush=True)
    return rows


def probe_cache(client):
    records = []
    for i, (original, similar, changed) in enumerate(PROBES, 1):
        for label, prompt in (
            ("first", original),
            ("repeat", original),
            ("paraphrase", similar),
            ("changed", changed),
        ):
            row = request(client, prompt, FAST, True)
            records.append(dict(group=i, kind=label, **row))
    return records


def run(client, tuning, holdout):
    print("1/3  Tuning on both fixed models", flush=True)
    trials = evaluate(client, tuning, FIXED, {}, SEED)
    profile, evidence = fit_profile(trials)
    print("2/3  Evaluating five policies on held-out prompts", flush=True)
    rows = evaluate(client, holdout, POLICIES, profile, SEED + 1)
    print("3/3  Checking cache behaviour separately", flush=True)
    return trials, evidence, rows, probe_cache(client)
