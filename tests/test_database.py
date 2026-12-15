
from fastapi.testclient import TestClient

from backend.main import app

from backend.database.db import (
    log_request,
    get_logs,
    get_stats
)


client = TestClient(app)


def sample_record():

    return {
        "selected_model": "mock-fast",
        "task_type": "general",
        "complexity": "simple",
        "routing_mode": "automatic",
        "input_tokens": 5,
        "output_tokens": 10,
        "latency_ms": 100.0,
        "estimated_cost": 0.0
    }


def test_empty_database():

    stats = get_stats()

    assert stats["total_requests"] == 0
    assert stats["total_tokens"] == 0


def test_log_request():

    request_id = log_request(sample_record())

    assert request_id == 1
    assert len(get_logs()) == 1


def test_database_statistics():

    log_request(sample_record())
    log_request(sample_record())

    stats = get_stats()

    assert stats["total_requests"] == 2
    assert stats["total_tokens"] == 30
    assert stats["average_latency_ms"] == 100.0


def test_generate_logging():

    response = client.post(
        "/generate",
        json={
            "prompt": "Hello AI",
            "model": "auto"
        }
    )

    assert response.status_code == 200
    assert response.json()["request_id"] == 1
    assert get_stats()["total_requests"] == 1


def test_logs_endpoint():

    log_request(sample_record())

    response = client.get("/logs")

    assert response.status_code == 200
    assert len(response.json()["logs"]) == 1


def test_stats_endpoint():

    log_request(sample_record())

    response = client.get("/stats")

    assert response.status_code == 200
    assert response.json()["total_requests"] == 1


def test_model_stats_endpoint():

    log_request(sample_record())

    response = client.get("/stats/models")

    assert response.status_code == 200

    model = response.json()["models"][0]

    assert model["selected_model"] == "mock-fast"
    assert model["requests"] == 1


def test_invalid_log_limit():

    response = client.get("/logs?limit=101")

    assert response.status_code == 422
