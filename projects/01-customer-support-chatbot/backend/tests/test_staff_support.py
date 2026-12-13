"""Kiểm hành trình hỗ trợ, cạnh tranh, quyền và cursor trên SQLite file thật."""

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Event
from unittest.mock import Mock

import pytest
from conftest import authenticate_client, new_conversation, send
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from support_chat.database import write_transaction
from support_chat.domain.entities import BotReply
from support_chat.repositories.models import Message, SupportOperation, User


def key():
    return uuid.uuid4().hex


@pytest.fixture
def people(app):
    with ExitStack() as stack:
        clients = {}
        for role in ["customer", "other", "staff", "staff2", "admin"]:
            client = stack.enter_context(TestClient(app, base_url="http://localhost"))
            account = authenticate_client(client, role + "@support.example.com")
            if role in {"staff", "staff2", "admin"}:
                with write_transaction(app.state.session_factory) as session:
                    session.get(User, account["id"]).role = "admin" if role == "admin" else "staff"
            clients[role] = client
        yield clients


def handoff(client, cid, request_id=None):
    return client.post(
        f"/api/v1/conversations/{cid}/handoff",
        json={"reason": "Cần hỗ trợ đổi hàng", "request_id": request_id or key()},
    )


def ticket(people):
    cid = new_conversation(people["customer"])
    result = handoff(people["customer"], cid)
    assert result.status_code == 200, result.text
    return cid, result.json()


def action(client, row, kind, **kwargs):
    payload = {"request_id": key(), "expected_revision": row["revision"], **kwargs}
    return client.post(f"/api/v1/staff/tickets/{row['id']}/{kind}", json=payload)


def claim(people, row, who="staff"):
    result = action(people[who], row, "claim")
    assert result.status_code == 200, result.text
    return result.json()


def test_full_customer_staff_round_trip_and_modes(people):
    cid, row = ticket(people)
    path = f"/api/v1/conversations/{cid}"
    before = people["customer"].get(path).json()
    assert before["status"] == "waiting_staff"
    assert (
        send(people["customer"], cid, "Tôi chưa dùng sản phẩm", key()).json()["message"]["turn_id"]
        is None
    )
    row = claim(people, row)
    assert (
        action(
            people["staff"], row, "messages", content="Mình sẽ kiểm tra điều kiện đổi hàng."
        ).status_code
        == 200
    )
    detail = people["customer"].get(path).json()
    assert detail["status"] == "staff_active"
    assert detail["messages"][-1]["role"] == "staff"
    assert detail["messages"][-1]["model_rounds"] == 0
    assert people["customer"].post(path + "/resume", json={}).status_code == 409
    row = people["staff"].get("/api/v1/staff/tickets/" + row["id"]).json()["selected_ticket"]
    assert action(people["staff"], row, "resolve", mode="bot").status_code == 200
    assert people["customer"].get(path).json()["status"] == "active"
    assert send(people["customer"], cid, "Xin chào", key()).status_code == 200
    next_row = handoff(people["customer"], cid).json()
    assert next_row["id"] != row["id"]
    next_row = claim(people, next_row)
    assert action(people["staff"], next_row, "resolve", mode="resolved").status_code == 200
    assert send(people["customer"], cid, "Gửi khi kết thúc", key()).status_code == 409
    assert people["customer"].post(path + "/resume", json={}).json()["status"] == "active"


def test_customer_messages_waiting_or_assigned_never_call_bot(people, app):
    cid, row = ticket(people)
    provider = Mock()
    provider.reply.side_effect = AssertionError("Tin cho nhân viên không được gọi bot.")
    app.state.services.chat.providers["demo"] = provider
    for status in ["waiting_staff", "staff_active"]:
        if status == "staff_active":
            claim(people, row)
        response = send(people["customer"], cid, "Thông tin gửi tới nhân viên", key())
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["turn_id"] is None
        assert result["message"]["turn_id"] is None
        assert result["message"]["model_rounds"] == 0
        assert result["message"]["role"] == "user"
        provider.reply.assert_not_called()
    detail = people["customer"].get(f"/api/v1/conversations/{cid}").json()
    assert not any(message["role"] == "assistant" for message in detail["messages"])


def test_replay_claim_message_resolve_after_state_changed(people, app):
    cid, row = ticket(people)
    operations = []
    for kind, extra in [
        ("claim", {}),
        ("messages", {"content": "Tin nhắn duy nhất"}),
        ("resolve", {"mode": "bot"}),
    ]:
        payload = {"request_id": key(), "expected_revision": row["revision"], **extra}
        url = f"/api/v1/staff/tickets/{row['id']}/{kind}"
        first = people["staff"].post(url, json=payload)
        assert first.status_code == 200, first.text
        row = first.json()
        operations.append((url, payload, row))
    for url, payload, result in operations:
        assert people["staff"].post(url, json=payload).json() == result
    with app.state.session_factory() as session:
        assert (
            len(
                session.scalars(
                    select(Message).where(Message.conversation_id == cid, Message.role == "staff")
                ).all()
            )
            == 1
        )
        assert (
            len(
                session.scalars(
                    select(SupportOperation).where(SupportOperation.conversation_id == cid)
                ).all()
            )
            == 4
        )


def test_two_staff_cannot_claim_same_ticket(people):
    _, row = ticket(people)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda who: action(people[who], row, "claim"), ["staff", "staff2"]))
    assert sorted(r.status_code for r in results) == [200, 409]


@pytest.mark.parametrize(
    "kind,extra", [("messages", {"content": "Không được gửi"}), ("resolve", {"mode": "resolved"})]
)
def test_only_assignee_or_admin_handles_ticket(people, kind, extra):
    _, row = ticket(people)
    row = claim(people, row)
    assert action(people["staff2"], row, kind, **extra).status_code == 403
    assert action(people["admin"], row, kind, **extra).status_code == 200


def test_waiting_ticket_requires_claim_before_reply(people):
    _, row = ticket(people)
    assert action(people["staff"], row, "messages", content="Chưa nhận").status_code == 409
    assert action(people["admin"], row, "resolve", mode="resolved").status_code == 409


@pytest.mark.parametrize("suffix", ["", "/events?after=0"])
def test_customer_cannot_read_staff_inbox_or_other_conversation(people, suffix):
    cid, row = ticket(people)
    assert people["other"].get(f"/api/v1/conversations/{cid}" + suffix).status_code == 404
    assert people["customer"].get(f"/api/v1/staff/tickets/{row['id']}" + suffix).status_code == 403
    assert people["customer"].get("/api/v1/staff/tickets").status_code == 403


def test_staff_cannot_use_customer_or_admin_routes(people):
    assert people["staff"].get("/api/v1/conversations").status_code == 403
    assert people["staff"].get("/api/v1/admin/orders").status_code == 403


def test_idempotency_payload_conflict_is_rejected(people):
    _, row = ticket(people)
    row = claim(people, row)
    request_id = key()
    assert (
        action(
            people["staff"], row, "messages", request_id=request_id, content="Một tin"
        ).status_code
        == 200
    )
    response = action(
        people["staff"], row, "messages", request_id=request_id, content="Đổi nội dung"
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "idempotency_conflict"


def test_customer_message_replay_after_resume_does_not_call_model(people, app):
    cid, row = ticket(people)
    request_id = key()
    first = send(people["customer"], cid, "Thông tin thêm", request_id)
    row = claim(people, row)
    action(people["staff"], row, "resolve", mode="bot")

    class ForbiddenProvider:
        def reply(self, *args, **kwargs):
            raise AssertionError("Không được gọi model cho replay tin hỗ trợ")

    app.state.services.chat.providers["demo"] = ForbiddenProvider()
    repeat = send(people["customer"], cid, "Thông tin thêm", request_id)
    assert repeat.status_code == 200
    assert repeat.json()["message"]["id"] == first.json()["message"]["id"]
    assert send(people["customer"], cid, "Nội dung khác", request_id).status_code == 409


def test_stale_ticket_revision_does_not_send_message(people):
    _, row = ticket(people)
    row = claim(people, row)
    assert action(people["staff"], row, "messages", content="Tin đầu").status_code == 200
    result = action(people["staff"], row, "messages", content="Tin từ tab cũ")
    assert result.status_code == 409
    assert result.json()["error"]["code"] == "revision_conflict"


def test_events_cursor_pages_without_gaps_and_no_model(people):
    cid, row = ticket(people)
    for i in range(5):
        assert send(people["customer"], cid, f"Thông tin {i}", key()).status_code == 200
    row = claim(people, row)
    assert action(people["staff"], row, "messages", content="Đã nhận đủ").status_code == 200
    path = f"/api/v1/conversations/{cid}"
    cursor = 0
    found = []
    while True:
        result = people["customer"].get(path + f"/events?after={cursor}&limit=2").json()
        found.extend(result["messages"])
        assert result["cursor"] > cursor
        cursor = result["cursor"]
        if not result["has_more"]:
            break
    detail = people["customer"].get(path).json()
    assert [m["id"] for m in found] == [m["id"] for m in detail["messages"]]
    assert [m["sequence"] for m in found] == list(range(1, len(found) + 1))
    assert all(m["model_rounds"] == 0 for m in found)
    assert people["customer"].get(path + f"/events?after={cursor}").json()["messages"] == []
    assert (
        people["staff"]
        .get(f"/api/v1/staff/tickets/{row['id']}/events?after={cursor}")
        .json()["status"]
        == "staff_active"
    )


def test_inbox_keyset_and_counts(people):
    rows = [ticket(people)[1] for _ in range(3)]
    first = people["staff"].get("/api/v1/staff/tickets?view=waiting&limit=2").json()
    assert first["counts"]["waiting"] == 3
    second = (
        people["staff"]
        .get(
            "/api/v1/staff/tickets",
            params={"view": "waiting", "limit": 2, "cursor": first["next_cursor"]},
        )
        .json()
    )
    assert len(first["items"]) == 2 and len(second["items"]) == 1
    assert len({r["id"] for r in first["items"] + second["items"]}) == 3
    claim(people, rows[0])
    assert people["staff"].get("/api/v1/staff/tickets?view=mine").json()["counts"]["mine"] == 1
    assert people["staff2"].get("/api/v1/staff/tickets?view=mine").json()["items"] == []
    assert people["admin"].get("/api/v1/staff/tickets?view=mine").json()["counts"]["mine"] == 1
    assert people["staff"].get("/api/v1/staff/tickets?cursor=bad").status_code == 422


def test_handoff_cancels_inflight_bot_and_epoch_fences_late_answer(people, app):
    customer = people["customer"]
    cid = new_conversation(customer)
    entered, release = Event(), Event()

    class Slow:
        def reply(self, *args, **kwargs):
            entered.set()
            assert release.wait(5)
            return BotReply("Không được xuất hiện sau handoff")

    app.state.services.chat.providers["demo"] = Slow()
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(send, customer, cid, "Xin chào", "cancel-bot-request")
        try:
            assert entered.wait(3)
            assert handoff(customer, cid).status_code == 200
            events = customer.get(f"/api/v1/conversations/{cid}/events?after=1").json()
            assert events["turn_updates"][0]["turn_status"] == "cancelled"
            assert customer.post(f"/api/v1/conversations/{cid}/resume", json={}).status_code == 200
        finally:
            release.set()
        assert result.result().status_code == 409
    detail = customer.get(f"/api/v1/conversations/{cid}").json()
    assert not any(m["role"] == "assistant" for m in detail["messages"])
    assert send(customer, cid, "Xin chào", "cancel-bot-request").status_code == 409


def test_handoff_retry_after_ticket_closed_does_not_reopen(people):
    cid = new_conversation(people["customer"])
    request_id = key()
    row = handoff(people["customer"], cid, request_id).json()
    old = row.copy()
    row = claim(people, row)
    assert action(people["staff"], row, "resolve", mode="bot").status_code == 200
    assert handoff(people["customer"], cid, request_id).json() == old
    assert people["customer"].get(f"/api/v1/conversations/{cid}").json()["status"] == "active"


def test_cancel_waiting_blocks_stale_claim(people):
    cid, row = ticket(people)
    assert (
        people["customer"].post(f"/api/v1/conversations/{cid}/resume", json={}).status_code == 200
    )
    assert action(people["staff"], row, "claim").status_code == 409
    next_row = handoff(people["customer"], cid).json()
    assert next_row["id"] != row["id"]


def test_revoked_staff_session_cannot_replay_write(people, app):
    _, row = ticket(people)
    row = claim(people, row)
    with write_transaction(app.state.session_factory) as session:
        session.get(User, row["assignee_id"]).status = "disabled"
    assert action(people["staff"], row, "messages", content="Đã khóa").status_code == 401


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO messages(id,conversation_id,role,content,created_at,sequence,legacy) VALUES ('invalid',:cid,'staff','bad','now',99,0)",
        "INSERT INTO messages(id,conversation_id,role,content,created_at,sequence,legacy) VALUES ('invalid',:cid,'user','bad','now',99,0)",
        "INSERT INTO tickets(id,conversation_id,reason,status,created_at) VALUES ('duplicate',:cid,'x','waiting','now')",
        "UPDATE tickets SET status='assigned' WHERE conversation_id=:cid",
        "UPDATE conversations SET status='handoff' WHERE id=:cid",
    ],
)
def test_database_constraints_reject_invalid_support_writes(people, app, statement):
    cid, _ = ticket(people)
    with pytest.raises(IntegrityError):
        with write_transaction(app.state.session_factory) as session:
            session.execute(text(statement), {"cid": cid})


def test_staff_handoff_keeps_verified_reference_but_requires_confirmation(people, app, settings):
    from support_chat.repositories.orders import OrderRepository
    from test_bounded_chat import bounded
    from test_dialogue_memory import MemoryClient

    customer = people["customer"]
    account = customer.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", account["email"], True)
    model = MemoryClient([("order_status", None, ["MAY-1001"], "requested")])
    app.state.services.chat.providers["demo"] = bounded(app, settings, model)
    cid = new_conversation(customer)
    assert send(customer, cid, "Tra MAY-1001", key()).status_code == 200
    row = handoff(customer, cid).json()
    assert send(customer, cid, "Đơn của tôi đang giao đúng không?", key()).status_code == 200
    assert len(model.calls) == 1
    row = claim(people, row)
    assert (
        action(people["staff"], row, "messages", content="Bạn có thể hỏi tiếp bot.").status_code
        == 200
    )
    row = people["staff"].get("/api/v1/staff/tickets/" + row["id"]).json()["selected_ticket"]
    assert action(people["staff"], row, "resolve", mode="bot").status_code == 200
    result = send(customer, cid, "Đơn đó khi nào đến?", key())
    assert result.status_code == 200
    assert "vẫn đang hỏi đơn MAY-1001" in result.json()["message"]["content"]
    assert not result.json()["message"]["sources"]
    sent = json.loads(model.calls[-1][-2]["content"])
    assert sent["reference_only_already_processed_context"] == []
    assert sent["dialogue_state"]["order_code"] == "MAY-1001"
    assert sent["dialogue_state"]["awaiting_order"] is False
    model.reference_confirmed = True
    result = send(customer, cid, "Đúng đơn đó", key())
    assert "Đơn MAY-1001:" in result.json()["message"]["content"]


def test_handoff_discards_unfinished_task_without_order_reference(people, app, settings):
    from test_bounded_chat import bounded
    from test_dialogue_memory import MemoryClient

    customer = people["customer"]
    model = MemoryClient([("order_status", None, [], "requested")])
    app.state.services.chat.providers["demo"] = bounded(app, settings, model)
    cid = new_conversation(customer)
    assert send(customer, cid, "Đơn của tôi tới đâu?", key()).status_code == 200
    assert handoff(customer, cid).status_code == 200
    assert customer.post(f"/api/v1/conversations/{cid}/resume", json={}).status_code == 200
    model.decisions = [("acknowledgment", None, [], "requested")]
    response = send(customer, cid, "ok", key())
    assert response.status_code == 200 and not response.json()["message"]["sources"]
    assert json.loads(model.calls[-1][-2]["content"])["dialogue_state"]["awaiting_order"] is False
