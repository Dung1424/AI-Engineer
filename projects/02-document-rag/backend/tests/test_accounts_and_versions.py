"""Quyền thật, phiên hết hạn và nguồn bất biến qua cập nhật tài liệu."""

from conftest import ask, authenticate, build, upload
from fastapi.testclient import TestClient

from document_rag.domain.schemas import GenerationDraft
from document_rag.main import create_app


def test_authentication_required_and_csrf_rotation(app):
    with TestClient(app, base_url="http://localhost") as browser:
        assert browser.get("/api/v1/documents").status_code == 401
        pre = browser.get("/api/v1/auth/me").json()
        payload = {"email": "new@example.test", "name": "Người dùng", "password": "NewPassword123"}
        assert browser.post("/api/v1/auth/register", json=payload).status_code == 403
        browser.headers.update(
            {"Origin": "http://localhost:5175", "X-CSRF-Token": pre["csrf_token"]}
        )
        registered = browser.post("/api/v1/auth/register", json=payload)
        assert registered.status_code == 201
        assert registered.json()["csrf_token"] != pre["csrf_token"]
        assert browser.post("/api/v1/auth/logout", json={}).status_code == 403
        browser.headers["X-CSRF-Token"] = registered.json()["csrf_token"]
        assert upload(browser).status_code == 201
        logged_out = browser.post("/api/v1/auth/logout", json={})
        assert logged_out.status_code == 200
        assert browser.get("/api/v1/documents").status_code == 401
        browser.headers["X-CSRF-Token"] = logged_out.json()["csrf_token"]
        logged_in = browser.post(
            "/api/v1/auth/login", json={"email": "NEW@example.test", "password": "NewPassword123"}
        )
        assert logged_in.status_code == 200
        assert len(browser.get("/api/v1/documents").json()["items"]) == 1


def test_old_cookie_is_revoked_and_credentials_not_exposed(client, app):
    from document_rag.repositories.auth import COOKIE_NAME

    old_cookie = client.cookies.get(COOKIE_NAME)
    value = client.post("/api/v1/auth/logout", json={}).json()
    with TestClient(app, base_url="http://localhost") as other:
        other.cookies.set(COOKIE_NAME, old_cookie)
        assert other.get("/api/v1/documents").status_code == 401
    assert "password" not in value and "workspace_id" not in value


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


def test_cannot_replace_another_accounts_document(settings, client, indexed):
    with TestClient(create_app(settings), base_url="http://localhost") as other:
        authenticate(other, "different@example.test")
        assert (
            other.post(
                "/api/v1/documents/" + indexed["id"] + "/versions",
                files={"file": ("p.txt", b"private text", "text/plain")},
            ).status_code
            == 404
        )


def test_logout_during_generation_cannot_finalize(client, app, indexed):
    class Generator:
        def generate(self, question, context):
            client.post("/api/v1/auth/logout", json={})
            return GenerationDraft(
                answer="Đổi trả trong 7 ngày.", citation_ids=[context[0]["id"]], abstained=False
            )

    app.state.answering.generators["ollama"] = Generator()
    assert ask(client, mode="ollama").status_code == 401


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
