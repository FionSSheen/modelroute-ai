"""Optional USD per million tokens, supplied by the operator."""
import math
import os
from backend.live_config import GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL


def rates(model):
    tier = {GROQ_FAST_MODEL: "FAST", GROQ_ADVANCED_MODEL: "ADVANCED"}.get(model)
    if not tier:
        return None
    keys = [f"GROQ_{tier}_{direction}_USD_PER_M" for direction in ("INPUT", "OUTPUT")]
    values = [os.getenv(key, "").strip() for key in keys]
    if not any(values):
        return None
    prices = tuple(map(float, values))
    if any(not math.isfinite(x) or x < 0 for x in prices):
        raise ValueError("Prices must be finite and non-negative")
    return prices


def estimate(model, inputs, outputs):
    if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
        raise ValueError("Invalid token usage")
    prices = rates(model)
    if prices is None:
        return 0.0
    return round((inputs * prices[0] + outputs * prices[1]) / 1_000_000, 10)
