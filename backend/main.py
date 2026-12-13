
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.providers.registry import (
    get_provider,
    list_models
)


app = FastAPI(
    title="ModelRoute AI",
    description="Intelligent Multi-LLM Routing Platform",
    version="0.1.0"
)


class PromptRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    model: str = "mock-fast"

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
    return {"models": list_models()}


@app.post("/generate")
def generate(request: PromptRequest):

    provider = get_provider(request.model)

    if provider is None:
        raise HTTPException(
            status_code=404,
            detail="Model not found"
        )

    result = provider.generate(request.prompt)

    return {
        "prompt": request.prompt,
        "selected_model": result.model,
        "response": result.response,
        "mode": "mock",
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "latency_ms": result.latency_ms,
        "estimated_cost": result.estimated_cost,
        "status": "success"
    }
  