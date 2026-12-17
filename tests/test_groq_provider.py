
import httpx
import pytest

from backend.providers.groq_provider import GroqProvider
from backend.providers.http_provider import ProviderError


MODEL = "openai/gpt-oss-20b"


def test_groq_success():

    def handler(request):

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

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.com"
    ) as client:

        provider = GroqProvider(MODEL, client)

        result = provider.generate("What is Python?")

        assert result.model == MODEL
        assert result.response == (
            "Python is a programming language."
        )
        assert result.input_tokens == 10
        assert result.output_tokens == 8
        assert result.estimated_cost == 0.0


def test_groq_rate_limit():

    def handler(request):

        return httpx.Response(429)

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.com"
    ) as client:

        provider = GroqProvider(MODEL, client)

        with pytest.raises(ProviderError) as error:

            provider.generate("Hello")

        assert error.value.retryable is False


def test_groq_server_error():

    def handler(request):

        return httpx.Response(500)

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.com"
    ) as client:

        provider = GroqProvider(MODEL, client)

        with pytest.raises(ProviderError) as error:

            provider.generate("Hello")

        assert error.value.retryable is True


def test_groq_invalid_response():

    def handler(request):

        return httpx.Response(
            200,
            json={"invalid": "response"}
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.com"
    ) as client:

        provider = GroqProvider(MODEL, client)

        with pytest.raises(ProviderError) as error:

            provider.generate("Hello")

        assert error.value.retryable is False


def test_groq_timeout():

    def handler(request):

        raise httpx.ReadTimeout(
            "Request timed out",
            request=request
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.com"
    ) as client:

        provider = GroqProvider(MODEL, client)

        with pytest.raises(ProviderError) as error:

            provider.generate("Hello")

        assert error.value.retryable is True
