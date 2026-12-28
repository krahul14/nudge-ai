import pytest
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

from app.core import database
from app.main import app


@pytest.fixture(autouse=True)
def mock_mongo(monkeypatch):
    client = AsyncMongoMockClient()
    db = client["test_ai_assistant"]
    database.mongodb.client = client
    database.mongodb.db = db
    monkeypatch.setattr(database, "connect_to_mongo", lambda: None)
    monkeypatch.setattr(database, "close_mongo_connection", lambda: None)
    yield db


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_auth_and_ai_agents_flow(client):
    # Register
    reg = client.post(
        "/api/auth/register",
        json={"name": "Rahul", "email": "rahul@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Chat: Create Task
    chat1 = client.post(
        "/api/chat",
        json={"message": "Add a task to complete FastAPI course tomorrow"},
        headers=headers,
    )
    assert chat1.status_code == 200
    assert chat1.json()["intent"] == "create_task"
    assert chat1.json()["agent"] == "TaskAgent"

    # Verify task was persisted
    tasks_res = client.get("/api/tasks", headers=headers)
    assert tasks_res.status_code == 200
    assert len(tasks_res.json()) == 1
    assert "FastAPI course" in tasks_res.json()[0]["title"]

    # Chat: Save Memory
    chat2 = client.post(
        "/api/chat",
        json={"message": "I prefer morning workouts."},
        headers=headers,
    )
    assert chat2.status_code == 200
    assert chat2.json()["intent"] == "save_memory"

    # Chat: Plan Day (uses memory!)
    chat3 = client.post(
        "/api/chat",
        json={"message": "Plan my day"},
        headers=headers,
    )
    assert chat3.status_code == 200
    assert chat3.json()["intent"] == "plan_day"
    assert "Morning Workout" in chat3.json()["reply"]

    # Chat: Save & Search Knowledge
    client.post(
        "/api/chat",
        json={"message": "Save note: FastAPI uses Pydantic v2 for validation"},
        headers=headers,
    )
    search_res = client.post(
        "/api/chat",
        json={"message": "What did I save about FastAPI?"},
        headers=headers,
    )
    assert search_res.status_code == 200
    assert "Pydantic v2" in search_res.json()["reply"]
