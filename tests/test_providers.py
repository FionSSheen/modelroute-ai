
from fastapi.testclient import TestClient

from backend.main import app
from backend.providers.registry import (
    get_provider,
    list_models
)


client = TestClient(app)


def test_fast_provider():
    provider = get_provider("mock-fast")
    result = provider.generate("Hello AI")

    assert result.model == "mock-fast"
    assert result.input_tokens == 2
    assert result.latency_ms > 0


def test_advanced_provider():
    provider = get_provider("mock-advanced")
    result = provider.generate("Hello AI")

    assert result.model == "mock-advanced"
    assert result.estimated_cost == 0.0


def test_model_registry():
    assert len(list_models()) == 2


def test_unknown_provider():
    assert get_provider("unknown") is None


def test_generate_advanced():
    response = client.post(
        "/generate",
        json={
            "prompt": "Explain Python",
            "model": "mock-advanced"
        }
    )

    assert response.status_code == 200
    assert response.json()["selected_model"] == "mock-advanced"


def test_invalid_model():
    response = client.post(
        "/generate",
        json={
            "prompt": "Hello",
            "model": "unknown"
        }
    )

    assert response.status_code == 404
  