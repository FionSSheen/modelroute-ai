
import httpx
import pytest

from backend.providers.http_provider import (
    HTTPProvider,
    ProviderError
)


def success_handler(request):
    return httpx.Response(
        200,
        json={
            "response": "Sample AI response",
            "input_tokens": 5,
            "output_tokens": 10,
            "estimated_cost": 0.0
        }
    )


def test_http_success():
    transport = httpx.MockTransport(success_handler)

    with httpx.Client(
        transport=transport,
        base_url="https://example.test"
    ) as client:

        provider = HTTPProvider("test-model", client)
        result = provider.generate("Explain Python")

        assert result.response == "Sample AI response"
        assert result.input_tokens == 5
        assert result.output_tokens == 10


def test_rate_limit():

    def handler(request):
        return httpx.Response(429)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://example.test"
    ) as client:

        provider = HTTPProvider("test-model", client)

        with pytest.raises(ProviderError, match="429"):
            provider.generate("Hello")


def test_timeout():

    def handler(request):
        raise httpx.ReadTimeout("Timed out")

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://example.test"
    ) as client:

        provider = HTTPProvider("test-model", client)

        with pytest.raises(
            ProviderError,
            match="timed out"
        ):
            provider.generate("Hello")


def test_invalid_response():

    def handler(request):
        return httpx.Response(200, json={})

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://example.test"
    ) as client:

        provider = HTTPProvider("test-model", client)

        with pytest.raises(
            ProviderError,
            match="Invalid provider response"
        ):
            provider.generate("Hello")
