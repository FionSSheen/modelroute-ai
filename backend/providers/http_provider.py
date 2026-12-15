
import time
import httpx

from backend.providers.base import (
    BaseProvider,
    ProviderResponse
)


class ProviderError(Exception):

    def __init__(self, message, retryable=True):
        super().__init__(message)
        self.retryable = retryable


class HTTPProvider(BaseProvider):

    def __init__(self, model_id, client):
        self.model_id = model_id
        self.client = client

    def generate(self, prompt):

        start = time.perf_counter()

        try:
            response = self.client.post(
                "/generate",
                json={
                    "model": self.model_id,
                    "prompt": prompt
                },
                timeout=20.0
            )

            response.raise_for_status()
            data = response.json()

            return ProviderResponse(
                model=self.model_id,
                response=data["response"],
                input_tokens=data["input_tokens"],
                output_tokens=data["output_tokens"],
                latency_ms=round(
                    (time.perf_counter() - start) * 1000,
                    2
                ),
                estimated_cost=data["estimated_cost"]
            )

        except httpx.TimeoutException:
            raise ProviderError("Provider timed out")

        except httpx.HTTPStatusError as error:

            status = error.response.status_code

            raise ProviderError(
                f"Provider HTTP error: {status}",
                retryable=(
                    status == 429 or 500 <= status < 600
                )
            )

        except httpx.RequestError:
            raise ProviderError("Connection failed")

        except (KeyError, ValueError, TypeError):
            raise ProviderError(
                "Invalid provider response",
                retryable=False
            )
