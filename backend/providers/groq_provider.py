from backend.pricing import estimate

import time
import httpx

from backend.providers.base import (
    BaseProvider,
    ProviderResponse
)

from backend.providers.http_provider import ProviderError


class GroqProvider(BaseProvider):

    def __init__(
        self,
        model_id,
        client,
        max_tokens=512
    ):

        self.model_id = model_id
        self.client = client
        self.max_tokens = max_tokens

    def generate(self, prompt):

        start = time.perf_counter()

        try:

            response = self.client.post(
                "/chat/completions",
                json={
                    "model": self.model_id,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_completion_tokens": self.max_tokens
                },
                timeout=30.0
            )

            response.raise_for_status()

            data = response.json()

            response_text = (
                data["choices"][0]["message"]["content"]
            )

            if not isinstance(response_text, str):
                raise ValueError("Invalid response")

            if not response_text.strip():
                raise ValueError("Empty response")

            usage = data["usage"]

            return ProviderResponse(
                model=self.model_id,
                truncated=data["choices"][0].get("finish_reason") == "length",
                response=response_text,
                input_tokens=usage["prompt_tokens"],
                output_tokens=usage["completion_tokens"],
                latency_ms=round(
                    (time.perf_counter() - start) * 1000,
                    2
                ),
                estimated_cost=estimate(self.model_id, usage["prompt_tokens"], usage["completion_tokens"])
            )

        except httpx.TimeoutException:

            raise ProviderError(
                "Groq provider timed out"
            )

        except httpx.HTTPStatusError as error:

            status = error.response.status_code

            raise ProviderError(
                f"Groq HTTP error: {status}",
                retryable=(500 <= status < 600)
            )

        except httpx.RequestError:

            raise ProviderError(
                "Groq connection failed"
            )

        except (
            KeyError,
            ValueError,
            TypeError,
            IndexError
        ):

            raise ProviderError(
                "Invalid Groq response",
                retryable=False
            )
