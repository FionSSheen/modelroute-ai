"""Save only derived metrics and case identifiers, with no prompts or answers."""

import csv
import hashlib
import json
import platform
from datetime import UTC, datetime

from .scoring import HERE, SEED, TASKS, pct, summarize


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def render(value):
    return "n/a" if value is None else str(value)


def save(trials, evidence, rows, probes, destination=HERE / "results"):
    now = datetime.now(UTC)
    directory = destination / now.strftime("%Y%m%d-%H%M%S-%fZ")
    directory.mkdir(parents=True, exist_ok=False)
    summary = summarize(rows)
    for name, items in (
        ("tuning_trials", trials),
        ("profile", evidence),
        ("requests", rows),
        ("comparison", summary),
        ("cache_checks", probes),
    ):
        write_csv(directory / f"{name}.csv", items)

    automatic = [r for r in rows if r["policy"] == "auto"]
    task_pct = pct([r["task_match"] for r in automatic])
    level_pct = pct([r["complexity_match"] for r in automatic])
    changes = [r for r in probes if r["kind"] == "changed" and r["hit"]]
    failures = sum(not r["ok"] for r in trials + rows + probes)
    meta = {
        "mode": "mock",
        "timestamp_utc": now.isoformat(),
        "seed": SEED,
        "python": platform.python_version(),
        "task_agreement_pct": task_pct,
        "complexity_agreement_pct": level_pct,
        "changed_meaning_hits": len(changes),
        "failed_trials": failures,
        "answer_quality": None,
        "billed_cost": None,
        "sha256": {
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("tune.csv", "holdout.csv", "scoring.py", "experiment.py")
        },
    }
    (directory / "metadata.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# ModelRoute AI · Offline benchmark",
        "",
        f"Run in mock mode at {now.isoformat()} with random seed {SEED}.",
        f"Each policy handled the same {len(automatic)} held-out prompts with caching disabled.",
        "",
        (
            "A target match means the model that served the request matched the suggested tier. "
            "These labels reflect a design preference. Mock models cannot establish answer quality or real savings."
        ),
        "",
        "| Policy | Served target % | Mean ms | p95 ms | Failed | Fallbacks | Input tokens | Output tokens | Estimated cost |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    columns = (
        "policy",
        "served_match_pct",
        "mean_ms",
        "p95_ms",
        "failures",
        "fallbacks",
        "input_tokens",
        "output_tokens",
        "estimated_cost",
    )
    for row in summary:
        lines.append("| " + " | ".join(render(row[c]) for c in columns) + " |")
    by_name = {row["policy"]: row for row in summary}
    auto = by_name["auto"]
    baseline = by_name["advanced_only"]
    lines.extend(["", "## Reading the comparison", ""])
    if auto["failures"] == baseline["failures"] == 0:
        delta = round(auto["mean_ms"] - baseline["mean_ms"], 2)
        match_delta = round(auto["served_match_pct"] - baseline["served_match_pct"], 2)
        lines.append(
            f"Auto minus advanced-only was {delta:+.2f} ms in mean time "
            f"and {match_delta:+.2f} percentage points in served target matches. "
            "A negative time difference means auto finished faster."
        )
    else:
        lines.append(
            "Some calls failed. Resolve those failures before interpreting differences in speed."
        )
    lines += [
        "",
        (
            "Times measure an in-process POST to /generate. The separate /route lookup and policy choice "
            "are excluded. Mock delay settings strongly affect the times. Failed calls count as misses for "
            "target agreement. Only successful calls contribute to timings, token totals and cost estimates."
        ),
        "",
        (
            "The token counts and estimated cost come from the mock responses. There is no billing measurement. "
            "No percentage cost savings are calculated from a zero baseline."
        ),
        "",
        (
            f"The profile used the built-in router on {by_name['profile']['profile_deferred']} "
            "held-out prompts because it lacked enough evidence for a different decision."
        ),
        "",
        "## Router diagnostics",
        "",
        (
            f"Task agreement was **{task_pct}%**. Complexity agreement was **{level_pct}%**. "
            "Each prompt counts once."
        ),
        "",
        "| Expected task | Prompts | Task match % | Complexity match % | Auto served target % |",
        "|---|---:|---:|---:|---:|",
    ]
    for task in TASKS:
        group = [r for r in automatic if r["expected_task"] == task]
        if group:
            stats = [
                pct([r[key] for r in group])
                for key in ("task_match", "complexity_match", "served_match")
            ]
            lines.append(
                f"| {task} | {len(group)} | " + " | ".join(map(str, stats)) + " |"
            )
    lines += [
        "",
        "## Separate cache checks",
        "",
        "| Probe | Requests | Exact hits | Semantic hits | Hit % | Failed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for kind in ("first", "repeat", "paraphrase", "changed"):
        group = [r for r in probes if r["kind"] == kind]
        counts = [
            sum(r["cache_type"] == key for r in group) for key in ("exact", "semantic")
        ]
        hit_pct = pct([r["hit"] for r in group if r["ok"]])
        lines.append(
            f"| {kind} | {len(group)} | {counts[0]} | {counts[1]} | {render(hit_pct)} | {sum(not r['ok'] for r in group)} |"
        )
    lines.extend(
        [
            "",
            (
                "Hit percentages use successful requests. The repeat should hit the exact cache. A paraphrase can hit or miss. "
                "A changed meaning should always miss. This deliberately repetitive set cannot estimate "
                "the hit rate of ordinary traffic."
            ),
            "",
        ]
    )
    if changes:
        lines.append(
            "**Warning**  Possible incorrect cache reuse in changed-meaning group(s) "
            + ", ".join(str(r["group"]) for r in changes)
            + ". Review cache_checks.csv."
        )
    else:
        lines.append("No changed-meaning probe produced a cache hit in this run.")
    if failures:
        lines += [
            "",
            f"**Review required**  {failures} trials failed across the experiment.",
        ]
    lines += [
        "",
        (
            "For a diagnosis, match an ID in requests.csv to the same ID in holdout.csv. "
            "Keep the evaluation labels separate from future tuning."
        ),
        "",
    ]
    target = directory / "report.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    print("\nMock results on held-out prompts")
    print(f"{'Policy':<16}{'Match %':>10}{'Mean ms':>12}{'P95 ms':>12}{'Failed':>9}")
    for r in summary:
        print(
            f"{r['policy']:<16}{r['served_match_pct']:>10}{render(r['mean_ms']):>12}"
            f"{render(r['p95_ms']):>12}{r['failures']:>9}"
        )
    print(f"Task match {task_pct}%  |  Complexity match {level_pct}%")
    print(f"Possible false cache hits on changed requests = {len(changes)}")
    print("Report saved to", target)
    return target
