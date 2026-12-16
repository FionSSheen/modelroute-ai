
from collections import Counter, defaultdict
from math import floor, ceil

from backend.database.db import get_connection
from backend.cache.cache import get_cache_stats


def get_records():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                selected_model,
                task_type,
                complexity,
                routing_mode,
                input_tokens,
                output_tokens,
                latency_ms,
                estimated_cost
            FROM request_logs
        """).fetchall()

    return [dict(row) for row in rows]


def percentile(values, percent):

    if not values:
        return 0.0

    values = sorted(values)

    position = (len(values) - 1) * percent / 100

    lower = floor(position)
    upper = ceil(position)

    if lower == upper:
        return round(values[lower], 2)

    result = (
        values[lower]
        + (values[upper] - values[lower])
        * (position - lower)
    )

    return round(result, 2)


def calculate_metrics(records):

    total = len(records)

    latencies = [
        row["latency_ms"] for row in records
    ]

    input_tokens = sum(
        row["input_tokens"] for row in records
    )

    output_tokens = sum(
        row["output_tokens"] for row in records
    )

    total_cost = sum(
        row["estimated_cost"] for row in records
    )

    return {
        "total_requests": total,

        "average_latency_ms": round(
            sum(latencies) / total, 2
        ) if total else 0.0,

        "minimum_latency_ms": round(
            min(latencies), 2
        ) if total else 0.0,

        "maximum_latency_ms": round(
            max(latencies), 2
        ) if total else 0.0,

        "p50_latency_ms": percentile(
            latencies, 50
        ),

        "p95_latency_ms": percentile(
            latencies, 95
        ),

        "total_input_tokens": input_tokens,

        "total_output_tokens": output_tokens,

        "total_tokens": (
            input_tokens + output_tokens
        ),

        "total_estimated_cost": round(
            total_cost, 8
        ),

        "average_cost_per_request": round(
            total_cost / total, 8
        ) if total else 0.0
    }


def get_overview():

    records = get_records()

    result = calculate_metrics(records)

    result["unique_models"] = len({
        row["selected_model"]
        for row in records
    })

    result["cache"] = get_cache_stats()

    return result


def get_model_comparison():

    records = get_records()

    groups = defaultdict(list)

    for row in records:

        groups[row["selected_model"]].append(
            row
        )

    models = []

    for model, requests in groups.items():

        metrics = calculate_metrics(requests)

        metrics["model"] = model

        metrics["request_share"] = round(
            len(requests) / len(records) * 100,
            2
        )

        models.append(metrics)

    models.sort(
        key=lambda item: item["average_latency_ms"]
    )

    return {
        "models": models,

        "fastest_observed_model": (
            models[0]["model"]
            if models else None
        ),

        "lowest_average_cost_model": (
            min(
                models,
                key=lambda item:
                item["average_cost_per_request"]
            )["model"]
            if models else None
        )
    }


def get_task_distribution():

    records = get_records()

    tasks = Counter(
        row["task_type"] for row in records
    )

    complexity = Counter(
        row["complexity"] for row in records
    )

    routing = Counter(
        row["routing_mode"] for row in records
    )

    return {
        "total_requests": len(records),

        "task_distribution": dict(tasks),

        "complexity_distribution": dict(
            complexity
        ),

        "routing_distribution": dict(routing)
    }


def get_cost_analysis():

    records = get_records()

    metrics = calculate_metrics(records)

    comparison = get_model_comparison()

    return {
        "total_estimated_cost":
            metrics["total_estimated_cost"],

        "average_cost_per_request":
            metrics["average_cost_per_request"],

        "total_input_tokens":
            metrics["total_input_tokens"],

        "total_output_tokens":
            metrics["total_output_tokens"],

        "total_tokens":
            metrics["total_tokens"],

        "cost_by_model": [
            {
                "model": item["model"],
                "estimated_cost":
                    item["total_estimated_cost"]
            }
            for item in comparison["models"]
        ]
    }


def get_cache_efficiency():

    stats = get_cache_stats()

    total = stats["total_cache_lookups"]

    stats["provider_calls_avoided"] = (
        stats["cache_hits"]
    )

    stats["miss_rate"] = round(
        stats["cache_misses"] / total * 100,
        2
    ) if total else 0.0

    return stats
