from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import authenticate, review_payload, sample
from fastapi.testclient import TestClient
from sqlalchemy import text

from document_intake.database import create_database
from document_intake.domain.errors import AppError


def test_sources_are_real_and_upload_is_idempotent(client):
    document = sample(client)
    duplicate = sample(client)
    assert duplicate["id"] == document["id"]
    assert len(client.get("/api/v1/workspace").json()["documents"]) == 1
    assert document["status"] == "needs_review"
    assert document["reviewed_count"] == 0
    for field in document["fields"]:
        for evidence in field["evidence"]:
            page = document["pages"][evidence["page"] - 1]
            assert page["text"][evidence["start"] : evidence["end"]] == evidence["quote"]
    assert (
        next(field for field in document["fields"] if field["key"] == "total")["normalized"]
        == "2750000"
    )


def test_review_approve_export_and_audit(client):
    document = sample(client)
    path = "/api/v1/documents/" + document["id"]
    assert client.get(path + "/export").status_code == 409
    assert client.post(path + "/approve", json={"revision": 1}).status_code == 409
    saved = client.put(path + "/review", json=review_payload(document))
    assert saved.status_code == 200, saved.text
    assert saved.json()["revision"] == 2
    approved = client.post(path + "/approve", json={"revision": 2})
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    exported = client.get(path + "/export")
    assert exported.status_code == 200
    assert "attachment" in exported.headers["content-disposition"]
    assert exported.json()["revision"] == 3
    assert [event["action"] for event in approved.json()["events"]] == [
        "approved",
        "review_saved",
        "extracted",
    ]
    assert len(approved.json()["events"][1]["changes"]) == 9
    # Sửa một bản đã xác nhận luôn quay về chờ đối chiếu.
    updated = client.put(path + "/review", json=review_payload(approved.json(), False)).json()
    assert updated["status"] == "needs_review"
    assert client.get(path + "/export").status_code == 409


def test_mismatch_blocks_approval_but_can_be_corrected(client):
    document = sample(client, "invoice-error")
    assert "total_mismatch" in {check["code"] for check in document["checks"]}
    payload = review_payload(document)
    path = "/api/v1/documents/" + document["id"]
    saved = client.put(path + "/review", json=payload).json()
    assert client.post(path + "/approve", json={"revision": saved["revision"]}).status_code == 409
    payload = review_payload(saved)
    next(field for field in payload["fields"] if field["key"] == "total")["value"] = "1.100.000"
    fixed = client.put(path + "/review", json=payload).json()
    total = next(field for field in fixed["fields"] if field["key"] == "total")
    assert total["suggested_value"] == "1.200.000"
    assert total["evidence"][0]["quote"] == "1.200.000"
    assert "manual_value" in {check["code"] for check in fixed["checks"]}
    assert client.post(path + "/approve", json={"revision": fixed["revision"]}).status_code == 200


def test_revision_conflict_does_not_overwrite(client):
    document = sample(client)
    path = "/api/v1/documents/" + document["id"]
    payload = review_payload(document)
    assert client.put(path + "/review", json=payload).status_code == 200
    assert client.put(path + "/review", json=payload).status_code == 409
    assert client.delete(path + "?revision=1").status_code == 409
    assert client.get(path).json()["revision"] == 2


def test_owner_isolation_across_all_document_routes(client, app):
    document = sample(client)
    stranger = TestClient(app, base_url="http://localhost")
    authenticate(stranger, email="stranger@example.test", name="Người lạ")
    path = "/api/v1/documents/" + document["id"]
    assert stranger.get("/api/v1/workspace").json()["documents"] == []
    for suffix in ["", "/original", "/export"]:
        assert stranger.get(path + suffix).status_code == 404
    assert stranger.put(path + "/review", json=review_payload(document)).status_code == 404
    assert stranger.post(path + "/approve", json={"revision": 1}).status_code == 404
    assert (
        stranger.post(path + "/reject", json={"revision": 1, "reason": "Từ chối"}).status_code
        == 404
    )
    assert stranger.delete(path + "?revision=1").status_code == 404
    stranger.close()


def test_delete_removes_original_and_events(client, settings):
    document = sample(client)
    path = "/api/v1/documents/" + document["id"]
    original = client.get(path + "/original")
    assert original.status_code == 200
    assert original.headers["content-type"] == "application/octet-stream"
    assert client.delete(path + "?revision=1").status_code == 204
    assert client.get(path + "/original").status_code == 404
    engine, _ = create_database(settings.database_path)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM review_events")).scalar() == 0
    finally:
        engine.dispose()


@pytest.mark.parametrize("change", ["missing", "duplicate", "unknown"])
def test_review_requires_exact_schema(client, change):
    document = sample(client)
    payload = review_payload(document)
    if change == "missing":
        payload["fields"].pop()
    elif change == "duplicate":
        payload["fields"].append(payload["fields"][0])
    else:
        payload["fields"][0]["key"] = "injected"
    response = client.put("/api/v1/documents/" + document["id"] + "/review", json=payload)
    assert response.status_code == 422


def test_origin_and_body_limits(client):
    assert (
        client.post(
            "/api/v1/samples/invoice", json={}, headers={"origin": "https://unrelated.example"}
        ).status_code
        == 403
    )
    assert client.post("/api/v1/samples/invoice", content=b"x" * 131073).status_code == 413
    assert (
        client.post(
            "/api/v1/documents/upload",
            files={"file": ("large.txt", b"x" * (4 * 1024 * 1024 + 1))},
            data={"kind": "invoice"},
        ).status_code
        == 413
    )


def test_simultaneous_revision_writers_only_one_commits(client, app):
    document = sample(client)
    with app.state.repository.session_factory() as session:
        owner = session.scalar(text("SELECT owner_id FROM documents"))
    repository = app.state.repository

    def update(_):
        try:
            repository.update(
                owner,
                document["id"],
                1,
                "review_saved",
                lambda kind, fields, items, dups: (fields, items, "needs_review"),
            )
            return "saved"
        except AppError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(update, range(2))) == ["revision_conflict", "saved"]


def test_contract_date_checks_and_database_survives_new_app(client, settings):
    document = sample(client, "contract")
    payload = review_payload(document)
    next(field for field in payload["fields"] if field["key"] == "end_date")["value"] = "01/01/2020"
    updated = client.put("/api/v1/documents/" + document["id"] + "/review", json=payload).json()
    assert "date_order" in {check["code"] for check in updated["checks"]}
    from document_intake.main import create_app

    with TestClient(
        create_app(settings), base_url="http://localhost", cookies=client.cookies
    ) as restarted:
        assert restarted.get("/api/v1/documents/" + document["id"]).json()["revision"] == 2
