"""Small, testable functions. This module never imports the application."""

import csv
import math
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, median

HERE = Path(__file__).resolve().parent
TASKS = (
    "general",
    "coding",
    "mathematics",
    "summarization",
    "translation",
    "reasoning",
)
LEVELS = ("simple", "medium", "complex")
FAST, ADVANCED = "mock-fast", "mock-advanced"
MODELS = (FAST, ADVANCED)
POLICIES = ("fast_only", "advanced_only", "random", "auto", "profile")
FIXED = {"fast_only": FAST, "advanced_only": ADVANCED}
SEED = 42
MIN_SAMPLES = 3


@dataclass(frozen=True)
class Case:
    id: str
    prompt: str
    task_type: str
    complexity: str
    target_model: str
    reference: str


def load_cases(folder=HERE):
    """Detect invalid labels, duplicated prompts, split leakage and missing rows."""
    ids, prompts = set(), set()
    parts = []
    for name, prefix, per_group in (("tune", "T", 4), ("holdout", "H", 3)):
        path = folder / f"{name}.csv"
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != list(Case.__annotations__):
                raise ValueError(f"Unexpected columns in {path.name}")
            cases = []
            for line, row in enumerate(reader, 2):
                if None in row or any(
                    not (value or "").strip() for value in row.values()
                ):
                    raise ValueError(
                        f"Missing or extra field in {path.name}, row {line}"
                    )
                case = Case(**row)
                key = " ".join(
                    unicodedata.normalize("NFKC", case.prompt).casefold().split()
                )
                if (
                    case.id in ids
                    or not case.id.startswith(prefix)
                    or not case.id[1:].isdigit()
                ):
                    raise ValueError(
                        f"Duplicate or invalid ID in {path.name}, row {line}"
                    )
                if key in prompts:
                    raise ValueError(f"Duplicate prompt at {case.id}")
                if (
                    case.task_type not in TASKS
                    or case.complexity not in LEVELS
                    or case.target_model not in MODELS
                    or len(case.prompt) > 4000
                ):
                    raise ValueError(f"Invalid label or prompt length at {case.id}")
                ids.add(case.id)
                prompts.add(key)
                cases.append(case)
        expected = {(task, level): per_group for task in TASKS for level in LEVELS}
        if Counter((c.task_type, c.complexity) for c in cases) != expected:
            raise ValueError(
                f"Expected {per_group} rows per task and level in {path.name}"
            )
        parts.append(cases)
    return tuple(parts)


def pct(values):
    return round(100 * fmean(values), 2) if values else None


def p95(values):
    """Nearest-rank percentile. For 20 ordered samples the 19th is p95."""
    if not values:
        return None
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


def fit_profile(rows):
    """Use only tuning outcomes, grouped by what the classifier actually predicted."""
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    for row in rows:
        if not row["id"].startswith("T") or row["policy"] not in FIXED:
            raise ValueError("Profile fitting accepts fixed-policy tuning rows only")
        key = (row["id"], row["policy"])
        if key in seen:
            raise ValueError("Repeated model trial for a tuning prompt")
        seen.add(key)
        group = row["predicted_task"], row["predicted_complexity"]
        groups[group][FIXED[row["policy"]]].append(row)

    profile, evidence = {}, []
    for group, trials in sorted(groups.items()):
        samples = [{r["id"] for r in trials[m]} for m in MODELS]
        if samples[0] != samples[1]:
            raise ValueError("Each tuning prompt must be tried on both models")
        ranks = {}
        for model in MODELS:
            completed = [
                r for r in trials[model] if r["ok"] and r["served_model"] == model
            ]
            times = [r["elapsed_ms"] for r in completed]
            # Both models see exactly the same prompts in each group.
            # Prefer successful target matches, then reliability, then speed.
            correct = sum(r["served_match"] for r in completed)
            latency = median(times) if times else None
            ranks[model] = (correct, len(completed), -latency if times else -math.inf)
            evidence.append(
                {
                    "predicted_task": group[0],
                    "predicted_complexity": group[1],
                    "model": model,
                    "n": len(trials[model]),
                    "direct_successes": len(completed),
                    "target_matches": correct,
                    "median_ms": latency,
                }
            )
        winner = max(MODELS, key=ranks.get)
        if (
            len(samples[0]) >= MIN_SAMPLES
            and ranks[winner][1] > 0
            and ranks[FAST] != ranks[ADVANCED]
        ):
            profile[group] = winner
        for row in evidence[-2:]:
            row["winner"] = profile.get(group, "auto")
    return profile, evidence


def choose(policy, predicted, profile, rng):
    """The function gets predictions only. It has no access to the answer key."""
    if policy == "random":
        return rng.choice(MODELS)
    if policy == "auto":
        return "auto"
    if policy == "profile":
        bucket = predicted["task_type"], predicted["complexity"]
        return profile.get(bucket, "auto")
    return FIXED[policy]


def summarize(rows):
    """Failures count against agreement. Time and token totals use successful rows."""
    summaries = []
    for policy in POLICIES:
        trials = [r for r in rows if r["policy"] == policy]
        if not trials:
            continue
        ok = [r for r in trials if r["ok"]]
        ms = [r["elapsed_ms"] for r in ok]
        summaries.append(
            {
                "policy": policy,
                "requests": len(trials),
                "successes": len(ok),
                "failures": len(trials) - len(ok),
                "served_match_pct": pct([r["served_match"] for r in trials]),
                "selected_match_pct": pct([r["selection_match"] for r in trials]),
                "mean_ms": round(fmean(ms), 2) if ms else None,
                "median_ms": round(median(ms), 2) if ms else None,
                "p95_ms": p95(ms),
                "input_tokens": sum(r["input_tokens"] for r in ok),
                "output_tokens": sum(r["output_tokens"] for r in ok),
                "estimated_cost": round(sum(r["estimated_cost"] for r in ok), 10)
                if ok
                else None,
                "fast_served": sum(r["served_model"] == FAST for r in ok),
                "advanced_served": sum(r["served_model"] == ADVANCED for r in ok),
                "fallbacks": sum(r["fallback"] for r in ok),
                "profile_deferred": sum(r["requested"] == "auto" for r in trials)
                if policy == "profile"
                else 0,
            }
        )
    return summaries
