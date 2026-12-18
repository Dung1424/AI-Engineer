import pytest
from fastapi.testclient import TestClient

from recommendation.cli import build_model, initialize_database
from recommendation.config import Settings
from recommendation.main import create_app


def authenticate(client, email="admin@may.vn", name="Quản trị", password="Password123!"):
    me = client.get("/api/auth/me").json()
    client.headers["X-CSRF-Token"] = me["csrf_token"]
    res = client.post(
        "/api/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    if res.status_code == 409:
        res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code in {200, 201}, res.text
    client.headers["X-CSRF-Token"] = res.json()["csrf_token"]
    return res.json()["user"]


@pytest.fixture
def system(tmp_path):
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        model_path=tmp_path / "model.json",
    )
    initialize_database(settings)
    build_model(settings)
    app = create_app(settings)
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        yield client, app, settings
