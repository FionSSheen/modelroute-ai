
import pytest

from unittest.mock import Mock
from fastapi.testclient import TestClient

from backend.main import app
from backend.providers.base import ProviderResponse
from backend.providers.http_provider import ProviderError
from backend.services import generation


client = TestClient(app)


def sample_response(model):

    return ProviderResponse(
        model=model,
        response="Successful response",
        input_tokens=5,
        output_tokens=10,
        latency_ms=100.0,
        estimated_cost=0.0
    )


def test_primary_success():

    result, execution = generation.generate_with_fallback(
        "Hello", "mock-fast"
    )

    assert result.model == "mock-fast"
    assert execution["total_attempts"] == 1
    assert execution["fallback_used"] is False


def test_retry_success(monkeypatch):

    provider = Mock()

    provider.generate.side_effect = [
        ProviderError("Temporary failure"),
        sample_response("mock-fast")
    ]

    monkeypatch.setattr(
        generation, "get_provider",
        lambda model: provider
    )

    monkeypatch.setattr(
        generation, "RETRY_DELAY", 0
    )

    result, execution = generation.generate_with_fallback(
        "Hello", "mock-fast"
    )

    assert result.model == "mock-fast"
    assert execution["total_attempts"] == 2
    assert execution["fallback_used"] is False


def test_fallback_success(monkeypatch):

    primary = Mock()
    secondary = Mock()

    primary.generate.side_effect = ProviderError(
        "Provider unavailable"
    )

    secondary.generate.return_value = sample_response(
        "mock-advanced"
    )

    providers = {
        "mock-fast": primary,
        "mock-advanced": secondary
    }

    monkeypatch.setattr(
        generation, "get_provider", providers.get
    )

    monkeypatch.setattr(
        generation, "RETRY_DELAY", 0
    )

    result, execution = generation.generate_with_fallback(
        "Hello", "mock-fast"
    )

    assert result.model == "mock-advanced"
    assert execution["fallback_used"] is True
    assert execution["total_attempts"] == 3


def test_all_models_fail(monkeypatch):

    provider = Mock()

    provider.generate.side_effect = ProviderError(
        "Unavailable"
    )

    monkeypatch.setattr(
        generation, "get_provider",
        lambda model: provider
    )

    monkeypatch.setattr(
        generation, "RETRY_DELAY", 0
    )

    with pytest.raises(generation.GenerationError) as error:

        generation.generate_with_fallback(
            "Hello", "mock-fast"
        )

    assert len(error.value.attempts) == 4


def test_permanent_failure(monkeypatch):

    primary = Mock()
    secondary = Mock()

    primary.generate.side_effect = ProviderError(
        "Authentication failed",
        retryable=False
    )

    secondary.generate.return_value = sample_response(
        "mock-advanced"
    )

    providers = {
        "mock-fast": primary,
        "mock-advanced": secondary
    }

    monkeypatch.setattr(
        generation, "get_provider", providers.get
    )

    result, execution = generation.generate_with_fallback(
        "Hello", "mock-fast"
    )

    assert execution["total_attempts"] == 2
    assert execution["fallback_used"] is True


def test_execution_endpoint():

    response = client.post(
        "/generate",
        json={
            "prompt": "Hello",
            "model": "auto"
        }
    )

    assert response.status_code == 200
    assert response.json()["execution"]["total_attempts"] == 1


def test_failure_endpoint(monkeypatch):

    provider = Mock()

    provider.generate.side_effect = ProviderError(
        "Unavailable"
    )

    monkeypatch.setattr(
        generation, "get_provider",
        lambda model: provider
    )

    monkeypatch.setattr(
        generation, "RETRY_DELAY", 0
    )

    response = client.post(
        "/generate",
        json={
            "prompt": "Hello",
            "model": "auto"
        }
    )

    assert response.status_code == 503
    assert len(response.json()["detail"]["attempts"]) == 4
