import httpx

from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.providers.groq_provider import GroqProvider


MODEL = "openai/gpt-oss-20b"


def simulated_response(request):

    return httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "content": "Python is a programming language."
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 8
            }
        }
    )


def test_hosted_model_integration():

    transport = httpx.MockTransport(
        simulated_response
    )

    with httpx.Client(
        transport=transport,
        base_url="https://example.invalid"
    ) as client:

        provider = GroqProvider(MODEL, client)

        with patch(
            "backend.main.get_provider",
            return_value=provider
        ), patch(
            "backend.services.generation.get_provider",
            return_value=provider
        ):

            with TestClient(app) as api:

                response = api.post(
                    "/generate",
                    json={
                        "prompt": "What is Python?",
                        "model": MODEL,
                        "use_cache": False
                    }
                )

                assert response.status_code == 200

                data = response.json()

                assert data["selected_model"] == MODEL
                assert data["input_tokens"] == 10
                assert data["output_tokens"] == 8
                assert data["status"] == "success"

                assert data["response"] == (
                    "Python is a programming language."
                )

                assert data["execution"]["fallback_used"] is False


def test_mock_mode_still_works():

    with TestClient(app) as api:

        response = api.post(
            "/generate",
            json={
                "prompt": "What is Python?",
                "model": "mock-fast",
                "use_cache": False
            }
        )

        assert response.status_code == 200

        data = response.json()

        assert data["mode"] == "mock"
        assert data["status"] == "success"


def test_backend_health():

    with TestClient(app) as api:

        response = api.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"