import pytest
from fastapi.testclient import TestClient

from document_intake.cli import initialize_database
from document_intake.config import Settings
from document_intake.main import create_app


@pytest.fixture
def settings(tmp_path):
    value = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        ocr_enabled=False,
        extraction_mode="hybrid",
        log_level="ERROR",
    )
    initialize_database(value)
    return value


@pytest.fixture
def app(settings):
    return create_app(settings)


def authenticate(
    client, email="reviewer@example.test", name="Người duyệt", password="Password123!"
):
    client.headers["Origin"] = "http://localhost:5177"
    bootstrap = client.get("/api/v1/auth/me").json()
    client.headers["X-CSRF-Token"] = bootstrap["csrf_token"]
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    client.headers["X-CSRF-Token"] = payload["csrf_token"]
    return payload["user"]


def login_client(client, email, password="Password123!"):
    client.headers["Origin"] = "http://localhost:5177"
    bootstrap = client.get("/api/v1/auth/me").json()
    client.headers["X-CSRF-Token"] = bootstrap["csrf_token"]
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    payload = response.json()
    client.headers["X-CSRF-Token"] = payload["csrf_token"]
    return payload["user"]


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
        authenticate(value)
        yield value


def sample(client, kind="invoice"):
    response = client.post("/api/v1/samples/" + kind, json={})
    assert response.status_code in {200, 201}, response.text
    return response.json()


def review_payload(document, reviewed=True):
    return {
        "revision": document["revision"],
        "fields": [
            {"key": field["key"], "value": field["value"], "reviewed": reviewed}
            for field in document["fields"]
        ],
    }
