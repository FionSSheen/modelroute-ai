
import time

from backend.providers.registry import get_provider
from backend.providers.http_provider import ProviderError

from backend.live_config import (
    GROQ_FAST_MODEL,
    GROQ_ADVANCED_MODEL
)


MAX_ATTEMPTS = 2
RETRY_DELAY = 0.2


FALLBACK_MODELS = {
    "mock-fast": "mock-advanced",
    "mock-advanced": "mock-fast",
    GROQ_FAST_MODEL: GROQ_ADVANCED_MODEL,
    GROQ_ADVANCED_MODEL: GROQ_FAST_MODEL
}


class GenerationError(Exception):

    def __init__(self, attempts):

        super().__init__("All available models failed")

        self.attempts = attempts


def generate_with_fallback(prompt, selected_model, allow_fallback=True):

    start = time.perf_counter()

    models = [selected_model]

    fallback_model = FALLBACK_MODELS.get(selected_model)

    if allow_fallback and fallback_model and fallback_model != selected_model:

        models.append(fallback_model)

    attempts = []

    for model in models:

        provider = get_provider(model)

        if provider is None:

            continue

        for attempt in range(1, MAX_ATTEMPTS + 1):

            try:

                result = provider.generate(prompt)

                attempts.append({
                    "model": model,
                    "attempt": attempt,
                    "status": "success"
                })

                return result, {
                    "original_model": selected_model,
                    "fallback_used": model != selected_model,
                    "total_attempts": len(attempts),
                    "attempts": attempts,
                    "total_latency_ms": round(
                        (time.perf_counter() - start) * 1000,
                        2
                    )
                }

            except ProviderError as error:
                from backend.budget import BudgetError
                if isinstance(error, BudgetError):
                    attempts.append(dict(model=model, attempt=attempt, status="stopped", reason=str(error)))
                    raise GenerationError(attempts) from error

                attempts.append({
                    "model": model,
                    "attempt": attempt,
                    "status": "failed"
                })

                if not error.retryable:

                    break

                if attempt < MAX_ATTEMPTS:

                    time.sleep(RETRY_DELAY)

    raise GenerationError(attempts)
