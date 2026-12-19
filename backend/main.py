
import time
import os
import secrets
from typing import Literal
from fastapi.responses import JSONResponse

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from backend.providers.registry import (
    get_provider,
    list_models,
    get_model_mode,
    live_routing_available
)

from backend.live_config import get_live_status, GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL
from backend.pricing import rates

from backend.routing.router import route_prompt

from backend.services.generation import (
    generate_with_fallback,
    GenerationError
)

from backend.database.db import (
    init_db,
    log_request,
    get_logs,
    get_stats,
    get_model_stats
)

from backend.cache.cache import (
    init_cache,
    find_cached_response,
    store_response,
    record_cache_event,
    get_cache_stats,
    clear_cache
)

from backend.analytics.metrics import (
    get_overview,
    get_model_comparison,
    get_task_distribution,
    get_cost_analysis,
    get_cache_efficiency
)


@asynccontextmanager
async def lifespan(app):

    init_db()
    init_cache()

    yield


app = FastAPI(
    title="ModelRoute AI",
    description="Intelligent Multi-LLM Routing Platform",
    version="0.1.0",
    lifespan=lifespan
)


@app.middleware("http")
async def authorize(request, call_next):
    key = os.getenv("MODELROUTE_API_KEY", "").strip()
    if key and request.url.path != "/health":
        supplied = request.headers.get("x-api-key", "")
        if not secrets.compare_digest(key.encode(), supplied.encode()):
            return JSONResponse({"detail": "API key required"}, status_code=401)
    return await call_next(request)


class PromptRequest(BaseModel):

    prompt: str = Field(
        min_length=1,
        max_length=4000
    )

    model: str = "mock-fast"

    use_cache: bool = False
    policy: Literal["balanced", "fast", "advanced"] = "balanced"
    allow_fallback: bool = True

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


@app.get("/live/status")
def live_status():

    return get_live_status()


class RouteRequest(PromptRequest):
    model: str = "auto"


@app.post("/route")
def analyze_route(request: RouteRequest):

    return resolve_route(request)


def resolve_route(request):
    routing = route_prompt(request.prompt)
    routing["policy"] = request.policy
    if request.model != "auto":
        if get_provider(request.model) is None:
            raise HTTPException(404, "Model not found")
        routing.update(selected_model=request.model, reason="Model selected manually.")
    elif request.policy != "balanced":
        live = live_routing_available()
        fast = GROQ_FAST_MODEL if live else "mock-fast"
        advanced = GROQ_ADVANCED_MODEL if live else "mock-advanced"
        routing.update(selected_model=fast if request.policy == "fast" else advanced,
                       reason=f"Preferred tier set to {request.policy}.")
    return routing


@app.post("/generate")
def generate(request: PromptRequest):

    start = time.perf_counter()

    routing = resolve_route(request)
    selected_model = routing["selected_model"]
    routing_mode = "automatic" if request.model == "auto" else "manual"
    cached = None

    if request.use_cache:

        cached = find_cached_response(
            request.prompt,
            selected_model,
            routing["task_type"]
        )

        if cached and cached["model"] != selected_model:

            cached = None

    if cached:

        record_cache_event(cached["cache_type"])

        model = cached["model"]

        response_text = cached["response"]

        input_tokens = 0
        output_tokens = 0
        estimated_cost = 0.0

        latency_ms = round(
            (time.perf_counter() - start) * 1000,
            2
        )

        execution = {
            "original_model": selected_model,
            "fallback_used": False,
            "total_attempts": 0,
            "attempts": [],
            "total_latency_ms": latency_ms
        }

        cache_info = {
            "hit": True,
            "type": cached["cache_type"],
            "similarity": cached["similarity"]
        }

    else:

        if request.use_cache:

            record_cache_event("miss")

        try:

            result, execution = generate_with_fallback(
                request.prompt,
                selected_model,
                allow_fallback=request.allow_fallback
            )

        except GenerationError as error:

            raise HTTPException(
                status_code=503,
                detail={
                    "message": "All available models failed",
                    "attempts": error.attempts
                }
            )

        model = result.model

        response_text = result.response

        input_tokens = result.input_tokens

        output_tokens = result.output_tokens

        estimated_cost = result.estimated_cost

        latency_ms = execution["total_latency_ms"]

        if request.use_cache:

            if not execution["fallback_used"] and not result.truncated:

                store_response(
                    request.prompt,
                    model,
                    response_text,
                    routing["task_type"]
                )

        cache_info = {
            "hit": False,
            "type": (
                "miss" if request.use_cache
                else "disabled"
            ),
            "similarity": None
        }

    request_id = log_request({
        "selected_model": model,
        "task_type": routing["task_type"],
        "complexity": routing["complexity"],
        "routing_mode": routing_mode,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost
    })

    return {
        "request_id": request_id,
        "prompt": request.prompt,
        "selected_model": model,
        "response": response_text,
        "mode": get_model_mode(model),
        "pricing_configured": rates(model) is not None,
        "routing_mode": routing_mode,
        "routing": routing,
        "execution": execution,
        "cache": cache_info,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "truncated": False if cached else result.truncated,
        "status": "success"
    }


@app.get("/logs")
def request_logs(
    limit: int = Query(default=20, ge=1, le=100)
):

    return {"logs": get_logs(limit)}


@app.get("/stats")
def statistics():

    return get_stats()


@app.get("/stats/models")
def model_statistics():

    return {"models": get_model_stats()}


@app.get("/cache/stats")
def cache_statistics():

    return get_cache_stats()


@app.delete("/cache")
def delete_cache():

    clear_cache()

    return {
        "message": "Cache cleared successfully"
    }


@app.get("/analytics/overview")
def analytics_overview():

    return get_overview()


@app.get("/analytics/models")
def analytics_models():

    return get_model_comparison()


@app.get("/analytics/tasks")
def analytics_tasks():

    return get_task_distribution()


@app.get("/analytics/cost")
def analytics_cost():

    return get_cost_analysis()


@app.get("/analytics/cache")
def analytics_cache():

    return get_cache_efficiency()


@app.get("/budget")
def budget():
    from backend.budget import usage
    return usage()
