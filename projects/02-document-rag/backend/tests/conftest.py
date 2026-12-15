import pytest
from fastapi.testclient import TestClient

from document_rag.cli import initialize_database
from document_rag.config import Settings
from document_rag.main import create_app


@pytest.fixture
def settings(tmp_path):
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        model_directory=tmp_path / "models",
        ollama_model="",
        cloudflare_model="@cf/zai-org/glm-4.7-flash",
        allow_offline_modes=True,
        default_generation="extractive",
        default_retrieval="tfidf",
        log_level="ERROR",
    )
    initialize_database(settings)
    return settings


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        yield client


def upload(
    client,
    name="policy.md",
    text="# Đổi trả\nĐược đổi trả trong 7 ngày khi sản phẩm còn nguyên tem.",
):
    return client.post(
        "/api/v1/documents/upload", files={"file": (name, text.encode("utf-8"), "text/plain")}
    )


def build(client):
    response = client.post("/api/v1/indexes", json={"backend": "tfidf"})
    assert response.status_code == 200, response.text
    return response.json()["index"]


def ask(client, **overrides):
    return client.post(
        "/api/v1/questions",
        json={
            "question": "Chính sách đổi trả trong bao lâu?",
            "mode": "extractive",
            "request_id": "test-rag-request-001",
            **overrides,
        },
    )


@pytest.fixture
def indexed(client):
    response = upload(client)
    assert response.status_code == 201, response.text
    build(client)
    return response.json()["document"]


def authenticate(client, email="reader@example.test"):
    client.headers["Origin"] = "http://localhost:5175"
    value = client.get("/api/v1/auth/me").json()
    client.headers["X-CSRF-Token"] = value["csrf_token"]
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "name": "Người đọc",
            "password": "ReaderPass1234",
        },
    )
    assert response.status_code == 201, response.text
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return response.json()
