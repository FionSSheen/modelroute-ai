
from backend.providers.mock import MockProvider


PROVIDERS = {
    "mock-fast": MockProvider("mock-fast", 0.1),
    "mock-advanced": MockProvider("mock-advanced", 0.3)
}


def get_provider(model_id):
    return PROVIDERS.get(model_id)


def list_models():
    return [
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
  