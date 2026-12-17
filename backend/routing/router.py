
from backend.routing.classifier import classify_task
from backend.routing.complexity import detect_complexity

from backend.providers.registry import (
    live_routing_available
)

from backend.live_config import (
    GROQ_FAST_MODEL,
    GROQ_ADVANCED_MODEL
)


def route_prompt(prompt):

    task_type = classify_task(prompt)

    analysis = detect_complexity(prompt, task_type)

    complexity = analysis["complexity"]

    live_mode = live_routing_available()

    if complexity == "simple":

        if live_mode:

            selected_model = GROQ_FAST_MODEL

        else:

            selected_model = "mock-fast"

        reason = (
            "Simple task detected. "
            "Fast model selected to reduce latency."
        )

    else:

        if live_mode:

            selected_model = GROQ_ADVANCED_MODEL

        else:

            selected_model = "mock-advanced"

        reason = (
            "Demanding task detected. "
            "Advanced model selected."
        )

    return {
        "task_type": task_type,
        "complexity": complexity,
        "complexity_score": analysis["score"],
        "word_count": analysis["word_count"],
        "selected_model": selected_model,
        "reason": reason
    }
