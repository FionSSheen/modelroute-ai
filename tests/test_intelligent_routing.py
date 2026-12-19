
import pytest

from backend.routing.classifier import classify_task
from backend.routing.complexity import detect_complexity
from backend.routing.router import route_prompt


# Task classification tests

@pytest.mark.parametrize("prompt, expected", [
    ("What is 12 times 6?", "mathematics"),
    ("Find the square root of 81", "mathematics"),
    ("Calculate 20 percent of 500", "mathematics"),
    ("Solve this logic puzzle", "reasoning"),
    ("Which item is the odd one out?", "reasoning"),
    ("How do you say apple in French?", "translation"),
    ("Condense this paragraph", "summarization"),
    ("Write a Java function", "coding"),
    ("Name the capital of India", "general"),
    ("What is Python?", "general"),
])
def test_improved_classification(prompt, expected):

    assert classify_task(prompt) == expected


# Complexity detection tests

@pytest.mark.parametrize("prompt, expected", [
    ("Hello", "simple"),
    ("Calculate 8 + 4", "simple"),
    ("Translate hello into Spanish", "simple"),
    ("Find the average of 5, 10 and 15", "medium"),
    ("Write Python code", "medium"),
    ("Design a distributed AI architecture", "complex"),
    ("Implement a cache and explain its time complexity",
     "complex"),
])
def test_improved_complexity(prompt, expected):

    task = classify_task(prompt)

    result = detect_complexity(prompt, task)

    assert result["complexity"] == expected


# Model selection tests

@pytest.mark.parametrize("prompt, expected", [
    ("What is Python?", "mock-fast"),
    ("Calculate 10 percent of 400", "mock-fast"),
    ("Find the average of 5, 10 and 15", "mock-fast"),
    ("Translate hello into German", "mock-fast"),
    ("Write Python code", "mock-advanced"),
    ("Debug this Python function", "mock-advanced"),
    ("Design a distributed AI architecture", "mock-advanced"),
    ("Prove this equation using induction", "mock-advanced"),
])
def test_intelligent_model_selection(
    prompt, expected, monkeypatch
):

    monkeypatch.setattr(
        "backend.routing.router.live_routing_available",
        lambda: False
    )

    result = route_prompt(prompt)

    assert result["selected_model"] == expected


# Response structure test

def test_routing_response_structure():

    result = route_prompt("Hello")

    required_fields = [
        "task_type",
        "complexity",
        "complexity_score",
        "word_count",
        "selected_model",
        "reason"
    ]

    for field in required_fields:

        assert field in result


# Case-insensitive classification

def test_uppercase_prompt():

    assert classify_task(
        "CALCULATE 10 + 20"
    ) == "mathematics"


# Whitespace handling

def test_whitespace_prompt():

    assert classify_task(
        "   Translate hello   "
    ) == "translation"


# Empty prompt handling at classifier level

def test_empty_prompt():

    assert classify_task("") == "general"


# Consistent routing

def test_consistent_routing(monkeypatch):

    monkeypatch.setattr(
        "backend.routing.router.live_routing_available",
        lambda: False
    )

    prompt = "Find the average of 10 and 20"

    first = route_prompt(prompt)
    second = route_prompt(prompt)

    assert first == second
