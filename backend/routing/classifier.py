
import re


TASK_KEYWORDS = {
    "translation": [
        "translate", "translation"
    ],
    "summarization": [
        "summarize", "summary", "condense"
    ],
    "coding": [
        "code", "coding", "python", "java",
        "program", "debug", "algorithm",
        "javascript", "sql"
    ],
    "mathematics": [
        "calculate", "equation", "solve",
        "integral", "mathematics"
    ],
    "reasoning": [
        "analyze", "compare", "evaluate",
        "design", "justify", "reasoning"
    ]
}


def classify_task(prompt):

    words = set(re.findall(r"\b\w+\b", prompt.lower()))

    if prompt.lower().startswith("what is "):
        return "general"

    for task, keywords in TASK_KEYWORDS.items():

        if any(word in words for word in keywords):
            return task

    return "general"
