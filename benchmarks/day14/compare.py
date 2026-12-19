
import csv
import subprocess
import statistics
import hashlib

from pathlib import Path
from time import perf_counter
from collections import defaultdict
from unittest.mock import patch

from backend.routing.router import route_prompt


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "benchmarks/day14/evaluation.csv"

BASELINE_TAG = "day13-baseline"


def load_baseline_file(filename, namespace):

    source = subprocess.check_output(
        [
            "git",
            "show",
            f"{BASELINE_TAG}:backend/routing/{filename}"
        ],
        cwd=ROOT,
        text=True
    )

    exec(
        compile(source, filename, "exec"),
        namespace
    )


def load_baseline_router():

    namespace = {}

    load_baseline_file(
        "classifier.py", namespace
    )

    old_classifier = namespace["classify_task"]

    load_baseline_file(
        "complexity.py", namespace
    )

    old_complexity = namespace["detect_complexity"]

    load_baseline_file(
        "router.py", namespace
    )

    namespace["classify_task"] = old_classifier

    namespace["detect_complexity"] = old_complexity

    namespace["live_routing_available"] = lambda: False

    return namespace["route_prompt"]


def evaluate(router, rows):

    total = len(rows)

    task_correct = 0
    complexity_correct = 0
    model_correct = 0

    advanced_count = 0

    latencies = []

    category_stats = defaultdict(
        lambda: [0, 0, 0, 0]
    )

    # Warm-up

    for row in rows:
        router(row["prompt"])

    for row in rows:

        result = router(row["prompt"])

        task_match = (
            result["task_type"] == row["task_type"]
        )

        complexity_match = (
            result["complexity"] == row["complexity"]
        )

        model_match = (
            result["selected_model"] == row["target_model"]
        )

        task_correct += int(task_match)

        complexity_correct += int(complexity_match)

        model_correct += int(model_match)

        if result["selected_model"] == "mock-advanced":

            advanced_count += 1

        stats = category_stats[row["task_type"]]

        stats[0] += 1
        stats[1] += int(task_match)
        stats[2] += int(complexity_match)
        stats[3] += int(model_match)

    # Measure routing computation time

    for _ in range(20):

        for row in rows:

            start = perf_counter()

            router(row["prompt"])

            elapsed = perf_counter() - start

            latencies.append(elapsed * 1000)

    return {
        "task": task_correct / total * 100,
        "complexity": complexity_correct / total * 100,
        "model": model_correct / total * 100,
        "advanced": advanced_count / total * 100,
        "latency": statistics.mean(latencies),
        "categories": category_stats
    }


def main():

    with DATASET.open(
        encoding="utf-8",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 54

    baseline_router = load_baseline_router()

    with patch(
        "backend.routing.router.live_routing_available",
        return_value=False
    ):

        baseline = evaluate(
            baseline_router, rows
        )

        optimized = evaluate(
            route_prompt, rows
        )

    print("\nDAY 14 ROUTING BENCHMARK")
    print("=" * 65)

    print("Evaluation prompts:", len(rows))

    print(
        "Dataset SHA256:",
        hashlib.sha256(DATASET.read_bytes()).hexdigest()
    )

    print(
        f"\n{'Metric':<28}"
        f"{'Day 13':>12}"
        f"{'Day 14':>12}"
        f"{'Change':>12}"
    )

    print("-" * 65)

    metrics = [
        ("Task agreement", "task"),
        ("Complexity agreement", "complexity"),
        ("Model agreement", "model"),
        ("Advanced model usage", "advanced")
    ]

    for label, key in metrics:

        old = baseline[key]
        new = optimized[key]

        print(
            f"{label:<28}"
            f"{old:>11.2f}%"
            f"{new:>11.2f}%"
            f"{new-old:>+9.2f} pp"
        )

    print("-" * 65)

    print(
        f"{'Mean routing latency (ms)':<28}"
        f"{baseline['latency']:>12.4f}"
        f"{optimized['latency']:>12.4f}"
    )

    print("\nCATEGORY-WISE COMPARISON")
    print("=" * 65)

    for category in optimized["categories"]:

        old = baseline["categories"][category]

        new = optimized["categories"][category]

        print(f"\n{category.upper()}")

        for label, index in [
            ("Task", 1),
            ("Complexity", 2),
            ("Model", 3)
        ]:

            old_pct = old[index] / old[0] * 100

            new_pct = new[index] / new[0] * 100

            print(
                f"{label:<15}"
                f"{old_pct:>8.2f}%"
                f" -> {new_pct:.2f}%"
            )

    print("\nBenchmark completed successfully.")


if __name__ == "__main__":

    main()
