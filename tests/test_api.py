
from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_health():

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_profile():

    response = client.get("/api/profile")

    assert response.status_code == 200

    assert "name" in response.json()


def test_update_profile():

    data = {
        "name": "Test User",
        "background": "Computer Science student",
        "interests": "Artificial Intelligence",
        "goals": "Build LIFEOS AI",
        "preferences": "Simple explanations",
        "constraints": "Limited time"
    }

    response = client.put(
        "/api/profile",
        json=data
    )

    assert response.status_code == 200

    assert response.json()["name"] == "Test User"


def test_empty_message():

    response = client.post(
        "/api/chat",
        json={"message": ""}
    )

    assert response.status_code == 422
