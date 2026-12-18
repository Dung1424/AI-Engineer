import uuid

import pytest
from conftest import authenticate
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from recommendation.domain.schemas import FeedbackInput
from recommendation.main import create_app
from recommendation.repositories.models import FeedbackEvent


def workspace(client):
    return client.get("/api/workspace").json()


def feedback(client, action="view", item_id="python-basics", **overrides):
    payload = {
        "request_id": uuid.uuid4().hex,
        "revision": workspace(client)["profile"]["revision"],
        "action": action,
    }
    if item_id is not None:
        payload["item_id"] = item_id
    return client.post("/api/feedback", json={**payload, **overrides})


def recommendations(client, **overrides):
    return client.post(
        "/api/recommendations",
        json={"revision": workspace(client)["profile"]["revision"], **overrides},
    )


def test_new_profile_falls_back_to_popularity(system):
    client, _, _ = system
    data = recommendations(client).json()
    assert data["effective_mode"] == "popular"
    assert data["fallback_reason"] == "cold_start"
    assert len(data["results"]) == 6
    assert data["positive_seeds"] == 0
    assert data["active_weights"] == {"content": 0, "collaborative": 0, "popular": 1}
    assert workspace(client)["model"]["synthetic"] is True


def test_feedback_changes_profile_and_score_explanation_sums(system):
    client, _, _ = system
    assert feedback(client, "like", value=True).status_code == 200
    data = recommendations(client, diversity_lambda=1.0).json()
    assert data["positive_seeds"] == 1
    assert data["revision"] == 1
    assert all(row["item_id"] != "python-basics" for row in data["results"])
    assert sum(data["active_weights"].values()) == pytest.approx(1)
    for row in data["results"]:
        if not row["evidence"]["cold_item_adaptive"]:
            assert sum(row["contributions"].values()) == pytest.approx(row["score"])


def test_duplicate_retry_after_later_write_is_safe(system):
    client, app, _ = system
    command = {
        "request_id": uuid.uuid4().hex,
        "revision": 0,
        "action": "view",
        "item_id": "python-basics",
    }
    assert client.post("/api/feedback", json=command).status_code == 200
    assert feedback(client, "like", value=True).status_code == 200
    replay = client.post("/api/feedback", json=command).json()
    assert replay == {"revision": 2, "applied_revision": 1, "duplicate": True}
    state = workspace(client)["profile"]["states"][0]
    assert state["views"] == 1 and state["liked"]
    assert (
        client.post("/api/feedback", json={**command, "item_id": "math-vectors"}).status_code == 409
    )
    with app.state.repository.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(FeedbackEvent)) == 2


def test_noop_and_capped_views_do_not_bump_revision(system):
    client, _, _ = system
    for _ in range(5):
        assert feedback(client).status_code == 200
    profile = workspace(client)["profile"]
    assert profile["revision"] == profile["states"][0]["views"] == 3
    assert len(profile["history"]) == 5
    assert feedback(client, "like", value=False).json()["changed"] is False


def test_seen_liked_hidden_filters_and_unhide(system):
    client, _, _ = system
    feedback(client, "view", "math-vectors")
    feedback(client, "like", "python-basics", value=True)
    feedback(client, "hide", "math-gradient", value=True)
    result = recommendations(client, mode="content", top_k=12).json()
    ids = {row["item_id"] for row in result["results"]}
    assert not ids & {"math-vectors", "python-basics", "math-gradient"}
    result = recommendations(client, mode="content", exclude_seen=False, top_k=12).json()
    ids = {row["item_id"] for row in result["results"]}
    assert "math-vectors" in ids
    assert not ids & {"python-basics", "math-gradient"}
    feedback(client, "hide", "math-gradient", value=False)
    result = recommendations(client, mode="content", category="math", top_k=12).json()
    assert "math-gradient" in {row["item_id"] for row in result["results"]}


def test_undo_like_removes_positive_signal(system):
    client, _, _ = system
    feedback(client, "like", value=True)
    feedback(client, "like", value=False)
    assert recommendations(client).json()["fallback_reason"] == "cold_start"


def test_hidden_item_does_not_contribute_even_if_liked(system):
    client, _, _ = system
    feedback(client, "like", value=True)
    feedback(client, "hide", value=True)
    assert recommendations(client).json()["positive_seeds"] == 0
    feedback(client, "hide", value=False)
    assert recommendations(client).json()["positive_seeds"] == 1


def test_category_filter_and_topk(system):
    client, _, _ = system
    feedback(client, "like", "math-vectors", value=True)
    result = recommendations(client, mode="content", category="vision", top_k=2).json()
    lookup = {item["id"]: item for item in workspace(client)["catalog"]}
    assert len(result["results"]) <= 2
    assert all(lookup[row["item_id"]]["category"] == "vision" for row in result["results"])
    assert recommendations(client, category="invalid").status_code == 422


def test_owner_isolation_and_online_does_not_change_community(system):
    client, app, _ = system
    initial_model = workspace(client)["model"]
    feedback(client, "like", value=True)
    with TestClient(app, base_url="http://localhost") as outsider:
        authenticate(outsider, email="member2@may.vn", name="Thành viên 2")
        assert workspace(outsider)["profile"] == {
            "revision": 0,
            "preferred_categories": [],
            "states": [],
            "history": [],
        }
        assert recommendations(outsider).json()["fallback_reason"] == "cold_start"
        feedback(outsider, "hide", value=True)
    own = workspace(client)
    assert own["profile"]["states"][0]["liked"] is True
    assert own["profile"]["states"][0]["hidden"] is False
    assert own["model"] == initial_model


def test_stale_feedback_and_recommendation_rejected(system):
    client, _, _ = system
    feedback(client)
    assert feedback(client, revision=0).status_code == 409
    assert recommendations(client, revision=0).status_code == 409
    assert workspace(client)["profile"]["states"][0]["views"] == 1


def test_snapshot_rechecked_after_scoring(system, monkeypatch):
    client, app, _ = system
    original = app.state.repository.confirm_revision

    def change_then_confirm(current_owner, revision):
        command = FeedbackInput(
            request_id=uuid.uuid4().hex, revision=revision, action="view", item_id="python-basics"
        )
        app.state.recommendations.feedback(current_owner, command)
        return original(current_owner, revision)

    monkeypatch.setattr(app.state.repository, "confirm_revision", change_then_confirm)
    assert recommendations(client).status_code == 409


def test_preset_and_reset_keep_audit_and_retry_does_not_reset_again(system):
    client, _, _ = system
    assert feedback(client, "preset", None, preset_id="vision").status_code == 200
    assert len(workspace(client)["profile"]["states"]) == 2
    command = {"request_id": uuid.uuid4().hex, "revision": 1, "action": "reset"}
    assert client.post("/api/feedback", json=command).status_code == 200
    assert workspace(client)["profile"]["states"] == []
    feedback(client, "like", value=True)
    assert client.post("/api/feedback", json=command).json()["duplicate"] is True
    profile = workspace(client)["profile"]
    assert profile["states"][0]["liked"]
    assert len(profile["history"]) == 3


@pytest.mark.parametrize(
    "payload",
    [
        {"action": "like", "item_id": "python-basics"},
        {"action": "view", "item_id": "python-basics", "value": True},
        {"action": "reset", "item_id": "python-basics"},
        {"action": "preset", "preset_id": "unknown"},
        {"action": "like", "item_id": "python-basics", "value": "true"},
        {"action": "view", "item_id": "python-basics", "owner_id": "someone"},
    ],
)
def test_invalid_commands(system, payload):
    client, _, _ = system
    assert (
        client.post(
            "/api/feedback", json={"request_id": uuid.uuid4().hex, "revision": 0, **payload}
        ).status_code
        == 422
    )
    assert workspace(client)["profile"]["revision"] == 0


def test_missing_item_model_and_http_boundaries(system):
    client, _, settings = system
    assert feedback(client, item_id="not-in-catalog").status_code == 404
    assert client.post("/api/feedback", content=b"x" * 65537).status_code == 413
    assert (
        client.post(
            "/api/feedback", json={}, headers={"Origin": "https://other.example"}
        ).status_code
        == 403
    )
    response = client.get("/api/workspace")
    assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"]
    assert "recommendation_auth_session" in client.cookies
    settings.model_path.unlink()
    with TestClient(create_app(settings), base_url="http://localhost") as missing:
        authenticate(missing)
        assert workspace(missing)["model"]["ready"] is False
        assert recommendations(missing).status_code == 503
        assert len(workspace(missing)["catalog"]) == 24
