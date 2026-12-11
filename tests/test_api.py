
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_models():
    response = client.get("/models")
    assert response.status_code == 200
    assert len(response.json()["models"]) == 2


def test_generate():
    response = client.post(
        "/generate",
        json={"prompt": "Explain Python"}
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "mock"


def test_empty_prompt():
    response = client.post(
        "/generate",
        json={"prompt": ""}
    )
    assert response.status_code == 422


def test_whitespace_prompt():
    response = client.post(
        "/generate",
        json={"prompt": "   "}
    )
    assert response.status_code == 422


def test_missing_prompt():
    response = client.post("/generate", json={})
    assert response.status_code == 422


def test_long_prompt():
    response = client.post(
        "/generate",
        json={"prompt": "a" * 4001}
    )
    assert response.status_code == 422
  