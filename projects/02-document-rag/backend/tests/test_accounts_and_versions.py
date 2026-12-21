"""Kho local mặc định và nguồn bất biến qua cập nhật phiên bản tài liệu."""

from conftest import ask, build
from fastapi.testclient import TestClient


def test_local_workspace_works_directly_without_authentication(app):
    with TestClient(app, base_url="http://localhost") as browser:
        ready = browser.get("/api/health/ready")
        assert ready.status_code == 200
        assert ready.json()["scope"] == "local_workspace"
        system = browser.get("/api/v1/system")
        assert system.status_code == 200
        assert system.json()["session_scope"] == "local_workspace"
        assert browser.get("/api/v1/documents").status_code == 200
        assert browser.get("/api/v1/workspace").status_code == 200
        assert browser.get("/api/v1/auth/me").status_code == 404


def test_version_preserves_source_history_and_requires_new_index(client, indexed):
    answer = ask(client).json()
    result = client.post(
        "/api/v1/documents/" + indexed["id"] + "/versions",
        files={
            "file": ("policy.md", "# Đổi trả\nĐược đổi trả trong 14 ngày.".encode(), "text/plain")
        },
    )
    assert result.status_code == 201, result.text
    current = result.json()["document"]
    assert current["version"] == 2 and current["family_id"] == indexed["family_id"]
    assert len(client.get("/api/v1/documents").json()["items"]) == 1
    old = client.get("/api/v1/documents/" + indexed["id"]).json()
    assert old["is_active"] is False and "7 ngày" in old["pages"][0]
    assert client.get("/api/v1/questions/" + answer["id"]).json()["outdated"] is True
    assert ask(client, request_id="after-version-001").status_code == 409
    assert (
        client.post(
            "/api/v1/documents/" + indexed["id"] + "/versions",
            files={"file": ("p.md", b"another changed version", "text/plain")},
        ).status_code
        == 409
    )
    build(client)
    assert "14 ngày" in ask(client, request_id="after-version-002").json()["answer"]
    assert client.delete("/api/v1/documents/" + current["id"]).status_code == 204
    assert client.get("/api/v1/documents/" + indexed["id"]).status_code == 404
    assert client.get("/api/v1/questions/" + answer["id"]).status_code == 404


def test_product_rejects_offline_modes_and_missing_model_is_explicit(client, app, indexed):
    app.state.settings.allow_offline_modes = False
    app.state.settings.default_generation = "cloudflare"
    assert ask(client).status_code == 422
    assert (
        client.post(
            "/api/v1/questions",
            json={"question": "Đổi trả trong bao lâu?", "request_id": "real-model-missing-001"},
        ).json()["error"]["code"]
        == "model_not_configured"
    )


def test_failed_version_upload_keeps_current_source_and_revision(client, app, indexed):
    before = client.get("/api/v1/workspace").json()
    app.state.settings.max_documents = 1
    response = client.post(
        "/api/v1/documents/" + indexed["id"] + "/versions",
        files={"file": ("updated.md", "Nội dung thay đổi hoàn toàn.".encode(), "text/plain")},
    )
    assert response.status_code == 422
    assert client.get("/api/v1/documents/" + indexed["id"]).json()["is_active"] is True
    assert client.get("/api/v1/workspace").json() == before
