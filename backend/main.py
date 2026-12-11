
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

app = FastAPI(
    title="ModelRoute AI",
    description="Intelligent Multi-LLM Routing Platform",
    version="0.1.0"
)


class PromptRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Prompt cannot be empty")
        return value


@app.get("/")
def home():
    return {
        "message": "Welcome to ModelRoute AI",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ModelRoute AI Backend"
    }


@app.get("/models")
def get_models():
    return {
        "models": [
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
    }


@app.post("/generate")
def generate(request: PromptRequest):
    return {
        "prompt": request.prompt,
        "selected_model": "mock-fast",
        "response": "This is a simulated AI response.",
        "mode": "mock",
        "status": "success"
    }
  