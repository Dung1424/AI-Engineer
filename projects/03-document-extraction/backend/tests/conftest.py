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


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
        value.headers["Origin"] = "http://localhost:5177"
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
