"""Mỗi test dùng database tạm đã migrate; không chạm dữ liệu người học."""

import pytest
from fastapi.testclient import TestClient
from support_chat.cli import initialize_database
from support_chat.config import Settings
from support_chat.main import create_app


@pytest.fixture
def settings(tmp_path):
    value = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        default_provider="demo",
        cloudflare_model="@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        cloudflare_use_environment_proxy=False,
        log_level="ERROR",
        ollama_model="",
    )
    initialize_database(value)
    from support_chat.database import create_database
    from support_chat.seed import seed_database

    engine, factory = create_database(value.database_path)
    seed_database(factory)
    engine.dispose()
    return value


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
        authenticate_client(value)
        yield value


def new_conversation(client, provider="demo"):
    response = client.post("/api/v1/conversations", json={"provider": provider})
    assert response.status_code == 201
    return response.json()["id"]


def send(
    client, conversation_id, content="Chính sách đổi trả thế nào?", request_id="request-test-001"
):
    return client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": content, "request_id": request_id},
    )


TEST_PASSWORD = "local-test-password-123"


def authenticate_client(value, email="customer@example.com"):
    value.headers["Origin"] = "http://localhost:8010"
    value.headers["X-CSRF-Token"] = value.get("/api/v1/auth/csrf").json()["csrf_token"]
    body = {"email": email, "password": TEST_PASSWORD}
    value.post("/api/v1/auth/register", json=body)
    result = value.post("/api/v1/auth/login", json=body)
    assert result.status_code == 200, result.text
    value.headers["X-CSRF-Token"] = result.json()["csrf_token"]
    return result.json()["user"]


@pytest.fixture
def actor(app):
    from support_chat.repositories.orders import OrderRepository

    with TestClient(app, base_url="http://localhost") as value:
        user = authenticate_client(value)
        OrderRepository(app.state.session_factory).assign("MAY-1001", user["email"], True)
        return app.state.services.auth.authenticate(value.cookies.get("support_session"))
