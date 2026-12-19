
import re

from backend.routing.classifier import classify_task
from backend.routing.complexity import detect_complexity

from backend.providers.registry import (
    live_routing_available
)

from backend.live_config import (
    GROQ_FAST_MODEL,
    GROQ_ADVANCED_MODEL
)


ADVANCED_REQUIREMENTS = [
    r"\b(?:preserv\w*|conflicting|trade[- ]offs?|idioms?|thread-safe|multi-step)\b",
    r"\bdebug\b",
    r"\bprove\b",
    r"\bderive\b",
    r"\boptimi[sz]\w*\b",
    r"\barchitecture\b",
    r"\bdistributed\b",
    r"\bprobability\b",
    r"\bcounterexample\b",
    r"\bambiguity\b",
    r"\bjustify\b",
    r"\bcompare\b",
    r"\bdisagreement\b",
    r"\bkeep the tense\b",
    r"\bshow the steps\b",
    r"\btime complexity\b",
    r"\bwrite python code\b"
]


def route_prompt(prompt):

    task_type = classify_task(prompt)

    analysis = detect_complexity(
        prompt,
        task_type
    )

    complexity = analysis["complexity"]

    text = prompt.lower().strip()

    advanced_required = any(
        re.search(pattern, text)
        for pattern in ADVANCED_REQUIREMENTS
    )

    # Intelligent tier selection

    if complexity == "complex":

        tier = "advanced"

        reason = (
            "Complex task detected. "
            "Advanced model selected."
        )

    elif advanced_required:

        tier = "advanced"

        reason = (
            "Task contains demanding requirements. "
            "Advanced model selected."
        )

    elif complexity == "medium":

        tier = "fast"

        reason = (
            "Medium task with manageable requirements. "
            "Fast model selected to reduce latency."
        )

    else:

        tier = "fast"

        reason = (
            "Simple task detected. "
            "Fast model selected to reduce latency."
        )

    # Select live or mock provider

    live_mode = live_routing_available()

    if tier == "fast":

        if live_mode:
            selected_model = GROQ_FAST_MODEL
        else:
            selected_model = "mock-fast"

    else:

        if live_mode:
            selected_model = GROQ_ADVANCED_MODEL
        else:
            selected_model = "mock-advanced"

    return {
        "task_type": task_type,
        "complexity": complexity,
        "complexity_score": analysis["score"],
        "word_count": analysis["word_count"],
        "selected_model": selected_model,
        "reason": reason
    }
