
import pytest

from fastapi.testclient import TestClient

from backend.main import app

from backend.database.db import log_request

from backend.cache.cache import record_cache_event

from backend.analytics.metrics import (
    percentile,
    calculate_metrics,
    get_overview,
    get_model_comparison,
    get_task_distribution,
    get_cost_analysis,
    get_cache_efficiency
)


client = TestClient(app)


@pytest.fixture
def sample_requests():

    log_request({
        "selected_model": "mock-fast",
        "task_type": "general",
        "complexity": "simple",
        "routing_mode": "automatic",
        "input_tokens": 10,
        "output_tokens": 20,
        "latency_ms": 100,
        "estimated_cost": 0.001
    })

    log_request({
        "selected_model": "mock-advanced",
        "task_type": "coding",
        "complexity": "complex",
        "routing_mode": "manual",
        "input_tokens": 20,
        "output_tokens": 40,
        "latency_ms": 300,
        "estimated_cost": 0.003
    })


def test_empty_analytics():

    result = calculate_metrics([])

    assert result["total_requests"] == 0

    assert result["average_latency_ms"] == 0

    assert result["total_tokens"] == 0


def test_percentile():

    values = [100, 200, 300]

    assert percentile(values, 50) == 200

    assert percentile(values, 95) == 290

    assert percentile([], 95) == 0


def test_overview(sample_requests):

    result = get_overview()

    assert result["total_requests"] == 2

    assert result["average_latency_ms"] == 200

    assert result["minimum_latency_ms"] == 100

    assert result["maximum_latency_ms"] == 300

    assert result["unique_models"] == 2


def test_token_tracking(sample_requests):

    result = get_overview()

    assert result["total_input_tokens"] == 30

    assert result["total_output_tokens"] == 60

    assert result["total_tokens"] == 90


def test_model_comparison(sample_requests):

    result = get_model_comparison()

    assert len(result["models"]) == 2

    assert result["fastest_observed_model"] == (
        "mock-fast"
    )

    assert result["lowest_average_cost_model"] == (
        "mock-fast"
    )


def test_task_distribution(sample_requests):

    result = get_task_distribution()

    assert result["task_distribution"] == {
        "general": 1,
        "coding": 1
    }

    assert result["routing_distribution"] == {
        "automatic": 1,
        "manual": 1
    }


def test_cost_analysis(sample_requests):

    result = get_cost_analysis()

    assert result["total_estimated_cost"] == (
        pytest.approx(0.004)
    )

    assert result["average_cost_per_request"] == (
        pytest.approx(0.002)
    )


def test_cache_efficiency():

    record_cache_event("exact")
    record_cache_event("semantic")
    record_cache_event("miss")
    record_cache_event("miss")

    result = get_cache_efficiency()

    assert result["cache_hits"] == 2

    assert result["hit_rate"] == 50

    assert result["miss_rate"] == 50

    assert result["provider_calls_avoided"] == 2


def test_empty_model_comparison():

    result = get_model_comparison()

    assert result["models"] == []

    assert result["fastest_observed_model"] is None


@pytest.mark.parametrize("endpoint", [
    "/analytics/overview",
    "/analytics/models",
    "/analytics/tasks",
    "/analytics/cost",
    "/analytics/cache"
])
def test_analytics_endpoints(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 200

    assert isinstance(response.json(), dict)
