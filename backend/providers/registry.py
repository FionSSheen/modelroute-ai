
import httpx

from backend.providers.mock import MockProvider
from backend.providers.groq_provider import GroqProvider

from backend.live_config import (
    GROQ_API_KEY,
    GROQ_BASE_URL,
    GROQ_FAST_MODEL,
    GROQ_ADVANCED_MODEL,
    GROQ_MAX_TOKENS,
    live_models_available
)


PROVIDERS = {
    "mock-fast": MockProvider("mock-fast", 0.1),
    "mock-advanced": MockProvider("mock-advanced", 0.3)
}


MODEL_DETAILS = [
    {
        "id": "mock-fast",
        "type": "mock",
        "purpose": "Simple tasks"
    },
    {
        "id": "mock-advanced",
        "type": "mock",
        "purpose": "Complex tasks"
    }
]


groq_client = None


if live_models_available():
    from backend.pricing import rates

    if not GROQ_BASE_URL.startswith("https://"):
        raise ValueError("Hosted API requires HTTPS")
    if GROQ_FAST_MODEL == GROQ_ADVANCED_MODEL or GROQ_MAX_TOKENS <= 0:
        raise ValueError("Set distinct hosted models and a positive token limit")
    for model in (GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL):
        if not model.strip() or model in {*PROVIDERS, "auto"}:
            raise ValueError("Invalid hosted model name")
        rates(model)  # Validate optional pricing before sending any requests.


    groq_client = httpx.Client(
        base_url=GROQ_BASE_URL,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        },
        follow_redirects=False
    )

    PROVIDERS[GROQ_FAST_MODEL] = GroqProvider(
        GROQ_FAST_MODEL,
        groq_client,
        GROQ_MAX_TOKENS
    )

    PROVIDERS[GROQ_ADVANCED_MODEL] = GroqProvider(
        GROQ_ADVANCED_MODEL,
        groq_client,
        GROQ_MAX_TOKENS
    )

    MODEL_DETAILS.extend([
        {
            "id": GROQ_FAST_MODEL,
            "type": "live",
            "purpose": "Simple tasks"
        },
        {
            "id": GROQ_ADVANCED_MODEL,
            "type": "live",
            "purpose": "Complex tasks"
        }
    ])


def get_provider(model_id):

    return PROVIDERS.get(model_id)


def list_models():

    return MODEL_DETAILS


def get_model_mode(model_id):

    for model in MODEL_DETAILS:

        if model["id"] == model_id:

            return model["type"]

    return "unknown"


def live_routing_available():

    return (
        live_models_available()
        and GROQ_FAST_MODEL in PROVIDERS
        and GROQ_ADVANCED_MODEL in PROVIDERS
    )


if live_models_available():
    from backend.budget import Metered
    for model_id in (GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL):
        PROVIDERS[model_id] = Metered(PROVIDERS[model_id])
