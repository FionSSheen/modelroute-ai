
import os
from dotenv import load_dotenv


load_dotenv()


ENABLE_LIVE_MODELS = (
    os.getenv("ENABLE_LIVE_MODELS", "false")
    .strip()
    .lower() == "true"
)

GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY", ""
).strip()

GROQ_BASE_URL = os.getenv(
    "GROQ_BASE_URL",
    "https://api.groq.com/openai/v1"
).rstrip("/")

GROQ_FAST_MODEL = os.getenv(
    "GROQ_FAST_MODEL",
    "openai/gpt-oss-20b"
)

GROQ_ADVANCED_MODEL = os.getenv(
    "GROQ_ADVANCED_MODEL",
    "openai/gpt-oss-120b"
)

GROQ_MAX_TOKENS = int(
    os.getenv("GROQ_MAX_TOKENS", "512")
)


def live_models_available():

    return (
        ENABLE_LIVE_MODELS
        and bool(GROQ_API_KEY)
    )


def get_live_status():

    return {
        "enabled": ENABLE_LIVE_MODELS,
        "api_key_configured": bool(GROQ_API_KEY),
        "available": live_models_available(),
        "fast_model": GROQ_FAST_MODEL,
        "advanced_model": GROQ_ADVANCED_MODEL
    }
