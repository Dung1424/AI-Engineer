import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from semantic_search.cli import initialize_database
from semantic_search.config import Settings
from semantic_search.main import create_app


def vector(dimension, position=0):
    result = [0.0] * dimension
    result[position] = 1.0
    return result


class FakeEncoder:
    """Dữ liệu xác định để kiểm luồng; không dùng đánh giá chất lượng model."""

    ready = True
    on_index = None
    on_query = None

    def status(self):
        return {
            kind: {"ready": self.ready, "fingerprint": f"test-{kind}", "dimension": dimension}
            for kind, dimension in [("text", 384), ("image", 512)]
        }

    def sanitize(self, data):
        return data

    def index(self, kind, assets):
        if self.on_index:
            self.on_index()
        dimension = self.status()[kind]["dimension"]
        return [
            {"asset_id": item["id"], "snippet": item["body"], "vector": vector(dimension)}
            for item in assets
        ]

    def query(self, kind, query):
        if self.on_query:
            self.on_query()
        return vector(self.status()[kind]["dimension"])

    def query_image(self, data):
        if self.on_query:
            self.on_query()
        return vector(512)


def authenticate(client, email="admin@may.vn", name="Admin Mây", password="Password123!"):
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    client.headers["X-CSRF-Token"] = me.json()["csrf_token"]
    reg = client.post(
        "/api/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    if reg.status_code == 409:
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200, login.text
        client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        return login.json()["user"]
    assert reg.status_code == 201, reg.text
    client.headers["X-CSRF-Token"] = reg.json()["csrf_token"]
    return reg.json()["user"]


@pytest.fixture
def system(tmp_path):
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        model_directory=tmp_path / "models",
        auto_index_on_write=False,
        persistent_worker_enabled=False,
        translator_enabled=False,
    )
    initialize_database(settings)
    encoder = FakeEncoder()
    app = create_app(settings, encoder)
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        yield client, app, encoder


@pytest.fixture
def jpeg():
    output = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(output, format="JPEG")
    return output.getvalue()
