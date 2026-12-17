from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import review_payload, sample
from fastapi.testclient import TestClient
from sqlalchemy import text

from image_review.database import create_database
from image_review.domain.errors import AppError
from image_review.domain.schemas import ReviewRequest


def test_upload_idempotency_does_not_change_review(client):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    reviewed = client.put(path + "/review", json=review_payload(image)).json()
    duplicate = sample(client)
    assert duplicate["id"] == image["id"]
    assert duplicate["revision"] == reviewed["revision"] == 2
    assert duplicate["status"] == "approved"
    assert len(client.get("/api/v1/workspace").json()["images"]) == 1


def test_analysis_never_automatically_approves(client):
    image = sample(client)
    assert len(image["analysis"]["perceptual_hash"]) == 16
    assert image["analysis"]["safety"]["status"] == "not_configured"
    assert image["status"] == "pending"
    assert "content_not_assessed" in {signal["code"] for signal in image["analysis"]["signals"]}


@pytest.mark.parametrize(
    "override",
    [
        {"inspected": False},
        {"reason": "     "},
        {"reason": "a"},
        {"decision": "auto_approved"},
        {"owner_id": "forged"},
    ],
)
def test_invalid_reviews_are_rejected(client, override):
    image = sample(client)
    response = client.put(
        "/api/v1/images/" + image["id"] + "/review", json=review_payload(image, **override)
    )
    assert response.status_code == 422


def test_review_history_and_json_export(client):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    approved = client.put(path + "/review", json=review_payload(image)).json()
    rejected = client.put(
        path + "/review",
        json=review_payload(
            approved, decision="rejected", reason="Cần chỉnh chất lượng trước khi sử dụng."
        ),
    ).json()
    assert rejected["revision"] == 3
    assert rejected["history"][0]["changes"]["before"]["status"] == "approved"
    assert rejected["history"][0]["changes"]["after"]["status"] == "rejected"
    exported = client.get(path + "/export")
    assert exported.status_code == 200
    assert "attachment" in exported.headers["content-disposition"]
    assert exported.json()["image"]["status"] == "rejected"


def test_reanalysis_keeps_old_snapshot_and_resets_decision(client):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    old_id = image["history"][0]["analysis_id"]
    approved = client.put(path + "/review", json=review_payload(image)).json()
    result = client.post(path + "/reanalyze", json={"revision": approved["revision"]})
    assert result.status_code == 200, result.text
    result = result.json()
    assert result["status"] == "pending"
    assert result["reason"] == ""
    assert result["revision"] == 3
    assert result["history"][0]["analysis_id"] != old_id
    assert client.get(path + f"/analyses/{old_id}").json() == image["analysis"]


def test_stale_review_reanalysis_delete_cannot_overwrite(client):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    assert client.put(path + "/review", json=review_payload(image)).status_code == 200
    assert client.put(path + "/review", json=review_payload(image)).status_code == 409
    assert client.post(path + "/reanalyze", json={"revision": 1}).status_code == 409
    assert client.delete(path + "?revision=1").status_code == 409


def test_reanalysis_does_not_replace_a_review_made_during_inference(client, app):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    analyzer = app.state.images.analyzer
    original = analyzer.run

    def delayed(data, canonical=False, policy=None):
        assert client.put(path + "/review", json=review_payload(image)).status_code == 200
        return original(data, canonical=canonical, policy=policy)

    analyzer.run = delayed
    response = client.post(path + "/reanalyze", json={"revision": 1})
    assert response.status_code == 409
    assert client.get(path).json()["status"] == "approved"
    assert len(client.get(path).json()["history"]) == 2


def test_owner_isolation_including_bytes_and_old_results(client, app):
    from conftest import authenticate

    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    other = TestClient(app, base_url="http://localhost")
    authenticate(other, email="other@may.vn", name="Other Admin")
    assert other.get("/api/v1/workspace").json()["images"] == []
    for suffix in ["", "/preview", "/export", f"/analyses/{image['history'][0]['analysis_id']}"]:
        assert other.get(path + suffix).status_code == 404
    assert other.put(path + "/review", json=review_payload(image)).status_code == 404
    assert other.post(path + "/reanalyze", json={"revision": 1}).status_code == 404
    assert other.delete(path + "?revision=1").status_code == 404
    other.close()


def test_delete_cascades_every_result(client, settings):
    image = sample(client)
    path = "/api/v1/images/" + image["id"]
    assert client.delete(path + "?revision=1").status_code == 204
    assert client.get(path + "/preview").status_code == 404
    engine, _ = create_database(settings.database_path)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM analyses")).scalar() == 0
            assert connection.execute(text("SELECT COUNT(*) FROM review_events")).scalar() == 0
    finally:
        engine.dispose()


def test_concurrent_reviews_only_one_writer_commits(client, app):
    image = sample(client)
    with app.state.repository.session_factory() as session:
        owner = session.scalar(text("SELECT owner_id FROM images"))
    request = ReviewRequest.model_validate(review_payload(image))

    def write(_):
        try:
            app.state.repository.review(owner, image["id"], request)
            return "saved"
        except AppError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(write, range(2))) == ["revision_conflict", "saved"]


def test_limits_origin_and_sample_path(client):
    assert (
        client.post(
            "/api/v1/samples/flower", json={}, headers={"Origin": "https://unrelated.example"}
        ).status_code
        == 403
    )
    assert client.post("/api/v1/samples/flower", content=b"x" * 65537).status_code == 413
    assert (
        client.post(
            "/api/v1/images/upload", files={"file": ("x.jpg", b"x" * (5 * 1024 * 1024 + 1))}
        ).status_code
        == 413
    )
    assert client.get("/api/v1/samples/unknown/preview").status_code == 404
