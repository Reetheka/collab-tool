import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app
import models, database

client = TestClient(app)

# Test setup to ensure a clean database for each test
@pytest.fixture(autouse=True)
def setup_db():
    models.Base.metadata.drop_all(bind=database.engine)
    models.Base.metadata.create_all(bind=database.engine)

def test_signup_and_login():
    # Signup
    response = client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    assert response.status_code == 201
    
    # Login
    response = client.post("/api/v1/auth/login", data={
        "username": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_workspace_and_tasks():
    # Setup User
    client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    login_res = client.post("/api/v1/auth/login", data={
        "username": "test@example.com",
        "password": "password123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Workspace
    ws_res = client.post("/api/v1/workspaces", json={"name": "Test WS"}, headers=headers)
    assert ws_res.status_code == 200
    ws_id = ws_res.json()["id"]

    # Create Task
    task_res = client.post(f"/api/v1/workspaces/{ws_id}/tasks", json={"title": "Test Task"}, headers=headers)
    assert task_res.status_code == 200
    task_id = task_res.json()["id"]
    assert task_res.json()["status"] == "YET_TO_START"

    # Valid Status Transition (YET_TO_START -> IN_PROGRESS)
    update_res = client.put(f"/api/v1/tasks/{task_id}", json={"status": "IN_PROGRESS"}, headers=headers)
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "IN_PROGRESS"

    # Invalid Status Transition (IN_PROGRESS -> VERIFIED)
    invalid_res = client.put(f"/api/v1/tasks/{task_id}", json={"status": "VERIFIED"}, headers=headers)
    assert invalid_res.status_code == 400

def test_unauthorized_access():
    # User 1
    client.post("/api/v1/auth/signup", json={"email": "u1@ex.com", "password": "p1", "full_name": "U1"})
    u1_login = client.post("/api/v1/auth/login", data={"username": "u1@ex.com", "password": "p1"}).json()
    
    # User 2
    client.post("/api/v1/auth/signup", json={"email": "u2@ex.com", "password": "p2", "full_name": "U2"})
    u2_login = client.post("/api/v1/auth/login", data={"username": "u2@ex.com", "password": "p2"}).json()

    # User 1 creates workspace
    headers_u1 = {"Authorization": f"Bearer {u1_login['access_token']}"}
    ws_res = client.post("/api/v1/workspaces", json={"name": "U1 WS"}, headers=headers_u1)
    ws_id = ws_res.json()["id"]

    # User 2 tries to access User 1's workspace channels
    headers_u2 = {"Authorization": f"Bearer {u2_login['access_token']}"}
    access_res = client.get(f"/api/v1/workspaces/{ws_id}/channels", headers=headers_u2)
    assert access_res.status_code == 403

def test_hotlists():
    # Setup User
    client.post("/api/v1/auth/signup", json={"email": "h@ex.com", "password": "p", "full_name": "H"})
    login_res = client.post("/api/v1/auth/login", data={"username": "h@ex.com", "password": "p"})
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    # Create Workspace and Task
    ws_id = client.post("/api/v1/workspaces", json={"name": "WS"}, headers=headers).json()["id"]
    task_id = client.post(f"/api/v1/workspaces/{ws_id}/tasks", json={"title": "T1"}, headers=headers).json()["id"]

    # Create Hotlist
    hl_res = client.post("/api/v1/hotlists", json={"name": "My Hotlist"}, headers=headers)
    assert hl_res.status_code == 200
    hl_id = hl_res.json()["id"]

    # Add task to Hotlist
    add_res = client.post(f"/api/v1/hotlists/{hl_id}/tasks/{task_id}", headers=headers)
    assert add_res.status_code == 200
    assert len(add_res.json()["tasks"]) == 1
