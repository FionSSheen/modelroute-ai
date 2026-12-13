
from fastapi.testclient import TestClient

from backend.main import app
from backend.routing.classifier import classify_task
from backend.routing.complexity import detect_complexity
from backend.routing.router import route_prompt


client = TestClient(app)


def test_general_classification():
    assert classify_task("What is Python?") == "general"


def test_coding_classification():
    assert classify_task("Write Python code") == "coding"


def test_math_classification():
    assert classify_task("Solve this equation") == "mathematics"


def test_translation_classification():
    assert classify_task("Translate hello") == "translation"


def test_summary_classification():
    assert classify_task("Summarize this text") == "summarization"


def test_simple_complexity():

    result = detect_complexity("Hello", "general")

    assert result["complexity"] == "simple"


def test_complex_detection():

    result = detect_complexity(
        "Design a distributed AI architecture",
        "reasoning"
    )

    assert result["complexity"] == "complex"
    assert result["score"] == 4


def test_fast_routing():

    result = route_prompt("What is Python?")

    assert result["selected_model"] == "mock-fast"


def test_advanced_routing():

    result = route_prompt("Write Python code")

    assert result["selected_model"] == "mock-advanced"


def test_route_endpoint():

    response = client.post(
        "/route",
        json={"prompt": "Hello"}
    )

    assert response.status_code == 200
    assert response.json()["complexity"] == "simple"


def test_automatic_generation():

    response = client.post(
        "/generate",
        json={
            "prompt": "Write Python code",
            "model": "auto"
        }
    )

    assert response.status_code == 200
    assert response.json()["selected_model"] == "mock-advanced"
    assert response.json()["routing_mode"] == "automatic"


def test_manual_generation():

    response = client.post(
        "/generate",
        json={
            "prompt": "Write Python code",
            "model": "mock-fast"
        }
    )

    assert response.status_code == 200
    assert response.json()["selected_model"] == "mock-fast"
    assert response.json()["routing_mode"] == "manual"
