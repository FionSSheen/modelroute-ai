
import re


ADVANCED_KEYWORDS = [
    "optimize",
    "architecture",
    "distributed",
    "advanced",
    "detailed",
    "multiple",
    "complex",
    "performance",
    "implement"
]


def detect_complexity(prompt, task_type):

    words = re.findall(r"\b\w+\b", prompt.lower())

    score = 0

    if len(words) > 20:
        score += 1

    if len(words) > 50:
        score += 2

    if task_type in [
        "coding", "mathematics", "reasoning"
    ]:
        score += 2

    for keyword in ADVANCED_KEYWORDS:
        if keyword in words:
            score += 1

    if score >= 4:
        complexity = "complex"

    elif score >= 2:
        complexity = "medium"

    else:
        complexity = "simple"

    return {
        "complexity": complexity,
        "score": score,
        "word_count": len(words)
    }
