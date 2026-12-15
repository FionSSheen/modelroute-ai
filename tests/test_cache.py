
import time

from fastapi.testclient import TestClient

from backend.main import app

from backend.cache import cache


client = TestClient(app)


def test_empty_cache():

    result = cache.find_cached_response(
        "What is Python?",
        "mock-fast",
        "general"
    )

    assert result is None


def test_exact_cache():

    cache.store_response(
        "What is Python?",
        "mock-fast",
        "Python is a programming language.",
        "general"
    )

    result = cache.find_cached_response(
        "What is Python?",
        "mock-fast",
        "general"
    )

    assert result["cache_type"] == "exact"
    assert result["similarity"] == 1.0


def test_semantic_cache():

    cache.store_response(
        "What is Python?",
        "mock-fast",
        "Python is a programming language.",
        "general"
    )

    result = cache.find_cached_response(
        "What is Python",
        "mock-fast",
        "general"
    )

    assert result["cache_type"] == "semantic"


def test_different_prompt():

    cache.store_response(
        "What is Python?",
        "mock-fast",
        "Python is a programming language.",
        "general"
    )

    result = cache.find_cached_response(
        "Explain photosynthesis",
        "mock-fast",
        "general"
    )

    assert result is None


def test_model_isolation():

    cache.store_response(
        "Hello",
        "mock-fast",
        "Hello response",
        "general"
    )

    result = cache.find_cached_response(
        "Hello",
        "mock-advanced",
        "general"
    )

    assert result is None


def test_cache_expiry(monkeypatch):

    cache.store_response(
        "Hello",
        "mock-fast",
        "Hello response",
        "general"
    )

    future = time.time() + cache.CACHE_TTL + 1

    monkeypatch.setattr(
        cache.time,
        "time",
        lambda: future
    )

    result = cache.find_cached_response(
        "Hello",
        "mock-fast",
        "general"
    )

    assert result is None


def test_generate_cache():

    payload = {
        "prompt": "What is Python?",
        "model": "auto",
        "use_cache": True
    }

    first = client.post(
        "/generate", json=payload
    )

    second = client.post(
        "/generate", json=payload
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["cache"]["hit"] is False
    assert second.json()["cache"]["hit"] is True

    assert second.json()["input_tokens"] == 0

    assert second.json()["execution"][
        "total_attempts"
    ] == 0


def test_cache_statistics():

    cache.record_cache_event("exact")
    cache.record_cache_event("semantic")
    cache.record_cache_event("miss")

    response = client.get("/cache/stats")

    assert response.status_code == 200

    data = response.json()

    assert data["cache_hits"] == 2
    assert data["cache_misses"] == 1
    assert data["hit_rate"] == 66.67


def test_clear_cache():

    cache.store_response(
        "Hello",
        "mock-fast",
        "Hello response",
        "general"
    )

    response = client.delete("/cache")

    assert response.status_code == 200
    assert cache.get_cache_stats()[
        "cached_responses"
    ] == 0


def test_cache_disabled():

    response = client.post(
        "/generate",
        json={
            "prompt": "Hello",
            "model": "auto",
            "use_cache": False
        }
    )

    assert response.status_code == 200
    assert response.json()["cache"]["type"] == "disabled"
    assert cache.get_cache_stats()[
        "cached_responses"
    ] == 0


def test_math_semantic_disabled():

    cache.store_response(
        "Calculate 5 + 5",
        "mock-advanced",
        "10",
        "mathematics"
    )

    result = cache.find_cached_response(
        "Calculate 5 + 6",
        "mock-advanced",
        "mathematics"
    )

    assert result is None
