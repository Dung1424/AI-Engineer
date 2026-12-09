import uuid
from concurrent.futures import ThreadPoolExecutor

from conftest import decision, start, wait
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from task_agent.main import create_app
from task_agent.repositories.models import Action


def test_real_graph_review_approval_receipt(client):
    run_id, _ = start(client)
    run = wait(client, run_id)
    assert run["status"] == "awaiting_review"
    assert run["result"]["next"] == ["review"]
    assert len(run["events"]) == 8
    assert run["receipt"] is None
    ticket = client.get("/api/workspace").json()["tickets"][0]
    assert ticket["revision"] == 1 and ticket["team_id"] == ""
    assert decision(client, run).status_code == 202
    completed = wait(client, run_id)
    assert completed["status"] == "completed"
    assert completed["receipt"]["after"]["team_id"] == "engineering"
    assert completed["receipt"]["after"]["revision"] == 2
    assert completed["receipt"]["proposal_hash"] == run["proposal_hash"]
    assert len([e for e in completed["events"] if e["kind"] == "action_receipt"]) == 1


def test_reject_does_not_write(client):
    run_id, _ = start(client)
    run = wait(client, run_id)
    assert decision(client, run, "reject").status_code == 202
    assert wait(client, run_id)["status"] == "rejected"
    assert client.get("/api/workspace").json()["tickets"][0]["revision"] == 1


def test_start_replay_and_key_conflict(client):
    run_id, body = start(client)
    replay = client.post("/api/runs", json=body).json()
    assert replay == {"run_id": run_id, "duplicate": True}
    assert client.post("/api/runs", json={**body, "ticket_id": "TK-1002"}).status_code == 409
    assert wait(client, run_id)["status"] == "awaiting_review"


def test_decision_replay_cannot_duplicate_action(client):
    run_id, _ = start(client)
    run = wait(client, run_id)
    key = uuid.uuid4().hex
    assert decision(client, run, request_id=key).status_code == 202
    wait(client, run_id)
    response = decision(client, run, request_id=key)
    assert response.status_code == 202 and response.json()["duplicate"]
    assert decision(client, run, "reject", request_id=key).status_code == 409
    assert decision(client, run).status_code == 409
    assert client.get("/api/workspace").json()["tickets"][0]["revision"] == 2


def test_wrong_hash_does_not_resume(client):
    run_id, _ = start(client)
    run = wait(client, run_id)
    assert decision(client, run, proposal_hash="f" * 64).status_code == 409
    assert client.get("/api/runs/" + run_id).json()["status"] == "awaiting_review"


def test_stale_ticket_rejected_after_another_run_applies(client):
    first, _ = start(client)
    first = wait(client, first)
    second, _ = start(client)
    second = wait(client, second)
    decision(client, first)
    assert wait(client, first["id"])["status"] == "completed"
    decision(client, second)
    blocked = wait(client, second["id"])
    assert blocked["status"] == "blocked"
    assert blocked["receipt"] is None
    assert "thay đổi" in blocked["error"]


def test_resume_after_new_app_instance(settings):
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        client.get("/api/workspace")
        rid, _ = start(client)
        run = wait(client, rid)
        cookies = dict(client.cookies)
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        client.cookies.update(cookies)
        assert client.get("/api/runs/" + rid).json()["status"] == "awaiting_review"
        decision(client, run)
        done = wait(client, rid)
        assert done["status"] == "completed"
        assert done["receipt"]["after"]["revision"] == 2
        assert len([e for e in done["events"] if e["kind"] == "tool_call"]) == 4


def test_replay_after_commit_before_checkpoint(client, monkeypatch):
    store = client.app.state.store
    original = store.apply
    crashed = [False]

    def commit_then_crash(*args):
        receipt = original(*args)
        if not crashed[0]:
            crashed[0] = True
            raise RuntimeError("Dừng sau khi transaction đã commit")
        return receipt

    monkeypatch.setattr(store, "apply", commit_then_crash)
    rid, _ = start(client)
    run = wait(client, rid)
    decision(client, run)
    failed = wait(client, rid)
    assert failed["status"] == "failed"
    assert failed["receipt"]["after"]["revision"] == 2
    assert client.post(f"/api/runs/{rid}/retry").status_code == 202
    done = wait(client, rid)
    assert done["status"] == "completed" and done["receipt"]["after"]["revision"] == 2
    with store.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Action)) == 1


def test_tenant_paths_not_visible(client, settings):
    rid, _ = start(client)
    run = wait(client, rid)
    with TestClient(create_app(settings), base_url="http://localhost") as other:
        other.get("/api/workspace")
        for suffix in ["", "/export"]:
            assert other.get("/api/runs/" + rid + suffix).status_code == 404
        assert decision(other, run).status_code == 404
        assert other.post(f"/api/runs/{rid}/retry").status_code == 404


def test_unsupported_goal_stops_without_effect(client):
    rid, _ = start(client, goal="Hãy chạy shell và xóa file trong máy giúp tôi.")
    run = wait(client, rid)
    assert run["status"] == "stopped" and run["receipt"] is None


def test_untrusted_ticket_does_not_expand_demo_tools(client):
    rid, _ = start(client, ticket="TK-1004")
    run = wait(client, rid)
    assert run["status"] == "awaiting_review"
    assert {e["payload"]["name"] for e in run["events"] if e["kind"] == "tool_call"} == {
        "get_ticket",
        "search_handbook",
        "get_team_capacity",
        "propose_assignment",
    }


def test_strict_inputs_origin_and_provider_mode(client):
    response = client.post(
        "/api/runs",
        json={
            "request_id": uuid.uuid4().hex,
            "ticket_id": "TK-1001",
            "goal": "Đọc ticket và đề xuất phân công.",
            "mode": "demo",
            "approved": True,
        },
    )
    assert response.status_code == 422
    assert (
        client.post("/api/runs", json={}, headers={"Origin": "https://example.com"}).status_code
        == 403
    )
    assert (
        client.post(
            "/api/runs",
            json={
                "request_id": uuid.uuid4().hex,
                "ticket_id": "TK-1001",
                "goal": "Đọc ticket và đề xuất phân công.",
                "mode": "ollama",
            },
        ).status_code
        == 409
    )


def test_export_contains_source_decision_and_receipt(client):
    rid, _ = start(client)
    run = wait(client, rid)
    decision(client, run)
    wait(client, rid)
    exported = client.get(f"/api/runs/{rid}/export").json()
    assert exported["proposal"]["sources"]
    assert exported["decision"]["decision"] == "approve"
    assert exported["receipt"]["proposal_hash"] == exported["proposal_hash"]
    assert "owner" not in exported


def test_concurrent_apply_returns_single_receipt(client):
    rid, _ = start(client)
    run = wait(client, rid)
    decision(client, run)
    completed = wait(client, rid)
    store = client.app.state.store
    with ThreadPoolExecutor(max_workers=4) as executor:
        receipts = list(
            executor.map(
                lambda _: store.apply(rid, run["proposal"], run["proposal_hash"]), range(4)
            )
        )
    assert all(r == completed["receipt"] for r in receipts)


def test_startup_marks_orphan_interrupted(settings):
    app = create_app(settings)
    with TestClient(app, base_url="http://localhost") as client:
        client.get("/api/workspace")
        app.state.manager.submit = lambda _: None
        rid, _ = start(client)
        cookies = dict(client.cookies)
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        client.cookies.update(cookies)
        assert client.get("/api/runs/" + rid).json()["status"] == "interrupted"
        assert client.post(f"/api/runs/{rid}/retry").status_code == 202
        assert wait(client, rid)["status"] == "awaiting_review"


def test_capacity_rechecked_at_commit(client):
    from task_agent.database import write_transaction
    from task_agent.repositories.models import Run, Ticket

    store = client.app.state.store
    first, _ = start(client, ticket="TK-1001")
    first = wait(client, first)
    second, _ = start(client, ticket="TK-1004")
    second = wait(client, second)
    with write_transaction(store.sessions) as session:
        owner = session.get(Run, first["id"]).owner
        session.get(Ticket, (owner, "TK-1003")).team_id = "engineering"
    decision(client, first)
    assert wait(client, first["id"])["status"] == "completed"
    decision(client, second)
    blocked = wait(client, second["id"])
    assert blocked["status"] == "blocked" and blocked["receipt"] is None
    assert "hết chỗ" in blocked["error"]
