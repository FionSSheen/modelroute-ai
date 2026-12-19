import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.cache.cache import store_response, find_cached_response
from backend.live_config import GROQ_FAST_MODEL
from backend.pricing import estimate
from backend.providers.http_provider import ProviderError
from backend.services.generation import generate_with_fallback, GenerationError

client = TestClient(app)


@pytest.mark.parametrize("tier", ["fast", "advanced"])
def test_preview_matches_execution(tier):
    body = dict(model="auto", prompt="Hello", policy=tier)
    preview = client.post("/route", json=body).json()
    assert client.get("/logs").json()["logs"] == []
    actual = client.post("/generate", json=body).json()
    assert actual["selected_model"] == preview["selected_model"] == f"mock-{tier}"


def test_manual_override():
    body = dict(model="mock-fast", policy="advanced", prompt="Hello")
    assert client.post("/route", json=body).json()["selected_model"] == "mock-fast"
    assert client.post("/route", json=dict(body, policy="other")).status_code == 422


def test_private_gateway(monkeypatch):
    monkeypatch.setenv("MODELROUTE_API_KEY", "temporary")
    assert client.get("/health").status_code == 200
    assert client.get("/logs").status_code == 401
    assert client.delete("/cache").status_code == 401
    assert client.get("/logs", headers={"X-API-Key": "temporary"}).status_code == 200


@pytest.mark.parametrize("changed", ["Can 2 dogs chase cats?", "Can cats chase 3 dogs?",
                                    "Can cats not chase 2 dogs?"])
def test_unsafe_reuse(changed):
    store_response("Can cats chase 2 dogs?", "mock-fast", "yes", "general")
    assert find_cached_response(changed, "mock-fast", "general") is None


def test_no_fallback(monkeypatch):
    class Failed:
        def generate(self, prompt):
            raise ProviderError("failure", retryable=False)
    monkeypatch.setattr("backend.services.generation.get_provider", lambda name: Failed())
    with pytest.raises(GenerationError) as exc:
        generate_with_fallback("Hello", "mock-fast", allow_fallback=False)
    assert len(exc.value.attempts) == 1


def test_pricing(monkeypatch):
    monkeypatch.setenv("GROQ_FAST_INPUT_USD_PER_M", "1")
    monkeypatch.setenv("GROQ_FAST_OUTPUT_USD_PER_M", "2")
    assert estimate(GROQ_FAST_MODEL, 100, 50) == .0002
    with pytest.raises(ValueError):
        estimate(GROQ_FAST_MODEL, -1, 0)


def test_real_adapter_path_without_network():
    import httpx
    from unittest.mock import patch
    from backend.providers.groq_provider import GroqProvider
    from backend.providers.registry import PROVIDERS

    def hosted(request):
        assert request.url.path == "/openai/v1/chat/completions"
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "ready"}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 2}
        })

    with httpx.Client(base_url="https://example.invalid/openai/v1",
                      transport=httpx.MockTransport(hosted)) as transport:
        provider = GroqProvider(GROQ_FAST_MODEL, transport)
        with patch.dict(PROVIDERS, {GROQ_FAST_MODEL: provider}), patch(
            "backend.routing.router.live_routing_available", return_value=True
        ):
            result = client.post("/generate", json={"model": "auto", "prompt": "Hi"})
            assert result.json()["selected_model"] == GROQ_FAST_MODEL
            assert result.json()["response"] == "ready"
