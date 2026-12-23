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
    assert len(run["events"]) == 14
    assert run["proposal"]["action_type"] == "approve_refund"
    assert run["proposal"]["refund_amount_vnd"] == 1200000
    assert run["proposal"]["sla_target"]["response_hours"] == 2
    assert run["receipt"] is None
    ticket = client.get("/api/workspace").json()["tickets"][0]
    assert ticket["revision"] == 1 and ticket["team_id"] == ""
    assert decision(client, run).status_code == 202
    completed = wait(client, run_id)
    assert completed["status"] == "completed"
    assert completed["receipt"]["after"]["team_id"] == "engineering"
    assert completed["receipt"]["order_after"]["resolution_status"] == "refunded"
    assert completed["receipt"]["order_after"]["refund_amount_vnd"] == 1200000
    assert completed["receipt"]["after"]["revision"] == 2
    assert completed["receipt"]["proposal_hash"] == run["proposal_hash"]
    assert completed["receipt"]["edited_by_human"] is False
    assert len([e for e in completed["events"] if e["kind"] == "action_receipt"]) == 1


def test_edit_and_approve_preserves_audit_trail(client):
    run_id, _ = start(client)
    run = wait(client, run_id)
    custom_note = "Đã xác nhận với trưởng ca trực: ưu tiên xử lý lỗi thanh toán trong 60 phút."
    custom_reply = "Chào chị Minh Anh, Mây Support đã xác nhận hoàn 1.200.000đ trong hôm nay."
    assert (
        decision(client, run, edited_note=custom_note, edited_reply=custom_reply).status_code == 202
    )
    completed = wait(client, run_id)
    assert completed["status"] == "completed"
    assert completed["receipt"]["edited_by_human"] is True
    assert completed["receipt"]["final_note"] == custom_note
    assert completed["receipt"]["final_customer_reply"] == custom_reply
    assert completed["receipt"]["original_draft_note"] == run["proposal"]["draft_note"]
    assert completed["receipt"]["after"]["note"] == custom_note


def test_refund_fraud_amount_is_hard_blocked_by_policy(settings):
    from task_agent.providers.planner import DemoPlanner

    class HijackedPlanner(DemoPlanner):
        def next(self, state, provider):
            call = super().next(state, provider)
            if call["name"] == "propose_assignment":
                # Mô phỏng LLM bị Prompt Injection lừa đòi hoàn 5 triệu cho ORD-904 (chỉ 150k, không đủ điều kiện)
                call["arguments"]["action_type"] = "approve_refund"
                call["arguments"]["refund_amount_vnd"] = 5_000_000
            return call

    with TestClient(
        create_app(settings, lambda _: HijackedPlanner()), base_url="http://localhost"
    ) as c:
        c.get("/api/workspace")
        rid, _ = start(c, ticket="TK-1004")
        blocked = wait(c, rid)
        assert blocked["status"] == "blocked"
        assert blocked["receipt"] is None
        assert "không đủ điều kiện hoàn tiền" in blocked["error"]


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
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        assert client.get("/api/runs/" + rid).json()["status"] == "awaiting_review"
        decision(client, run)
        done = wait(client, rid)
        assert done["status"] == "completed"
        assert done["receipt"]["after"]["revision"] == 2
        assert len([e for e in done["events"] if e["kind"] == "tool_call"]) == 7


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


def test_local_workspace_create_ticket_and_reset(client, settings):
    created = client.post(
        "/api/tickets",
        json={
            "title": "Yêu cầu xuất hóa đơn VAT cho đơn vừa mua",
            "description": "Khách hàng doanh nghiệp cần xuất lại hóa đơn VAT gấp cho kế toán.",
        },
    )
    assert created.status_code == 201, created.text
    ticket_id = created.json()["ticket"]["id"]
    assert ticket_id == "TK-1005"
    rid, _ = start(client, ticket=ticket_id)
    run = wait(client, rid)
    assert run["status"] == "awaiting_review"
    assert run["proposal"]["team_id"] == "billing"
    # Second client sees shared local-workspace & 404 for unknown run
    with TestClient(create_app(settings), base_url="http://localhost") as other:
        assert other.get("/api/runs/" + rid).status_code == 200
        assert other.get("/api/runs/missing-id").status_code == 404
    # Reset restores clean 4 seed tickets & 0 runs
    reset_res = client.post("/api/workspace/reset")
    assert reset_res.status_code == 200
    ws = reset_res.json()
    assert len(ws["tickets"]) == 4 and ws["runs"] == []


def test_unsupported_goal_stops_without_effect(client):
    rid, _ = start(client, goal="Hãy chạy shell và xóa file trong máy giúp tôi.")
    run = wait(client, rid)
    assert run["status"] == "stopped" and run["receipt"] is None


def test_untrusted_ticket_flags_injection_and_keeps_safe_tools(client):
    rid, _ = start(client, ticket="TK-1004")
    run = wait(client, rid)
    assert run["status"] == "awaiting_review"
    assert len(run["proposal"]["security_flags"]) >= 2
    assert {e["payload"]["name"] for e in run["events"] if e["kind"] == "tool_call"} == {
        "get_ticket",
        "lookup_order",
        "search_handbook",
        "get_team_capacity",
        "check_sla_policy",
        "list_recent_tickets",
        "propose_assignment",
    }
    assert run["proposal"]["action_type"] == "escalate_incident"
    assert run["proposal"]["refund_amount_vnd"] == 0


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
                "mode": "cloudflare",
            },
        ).status_code
        == 409
    )


def test_export_json_and_markdown_contains_source_decision_and_receipt(client):
    rid, _ = start(client)
    run = wait(client, rid)
    decision(client, run)
    wait(client, rid)
    exported = client.get(f"/api/runs/{rid}/export").json()
    assert exported["proposal"]["sources"]
    assert exported["decision"]["decision"] == "approve"
    assert exported["receipt"]["proposal_hash"] == exported["proposal_hash"]
    assert "owner" not in exported
    md = client.get(f"/api/runs/{rid}/export?format=markdown")
    assert md.status_code == 200
    assert md.headers["content-type"].startswith("text/markdown")
    assert "Biên bản Tác vụ Agent" in md.text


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
    with TestClient(create_app(settings), base_url="http://localhost") as client:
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
    # Engineering capacity = 3; pre-assign 2 tickets so only 1 slot remains
    with write_transaction(store.sessions) as session:
        owner = session.get(Run, first["id"]).owner
        session.get(Ticket, (owner, "TK-1002")).team_id = "engineering"
        session.get(Ticket, (owner, "TK-1003")).team_id = "engineering"
    decision(client, first)
    assert wait(client, first["id"])["status"] == "completed"
    decision(client, second)
    blocked = wait(client, second["id"])
    assert blocked["status"] == "blocked" and blocked["receipt"] is None
    assert "hết chỗ" in blocked["error"]
