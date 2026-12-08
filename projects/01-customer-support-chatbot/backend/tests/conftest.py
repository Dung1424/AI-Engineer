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
        log_level="ERROR",
        ollama_model="",
    )
    initialize_database(value)
    return value


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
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
