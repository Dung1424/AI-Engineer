"""Luồng nhiều lượt qua API/DB thật; model giả chỉ kiểm quyết định/trạng thái đã được cấp."""

import json
import uuid
from types import SimpleNamespace

import pytest
from conftest import new_conversation, send
from sqlalchemy import select
from support_chat.database import write_transaction
from support_chat.repositories.models import Order, Turn
from support_chat.repositories.orders import OrderRepository
from support_chat.services import dialogue_context
from test_bounded_chat import bounded, install
from test_dialogue_analysis import AnalysisClient


class MemoryClient(AnalysisClient):
    reset_order_context = False
    reference_confirmed = False

    def complete(self, messages, remaining, **kwargs):
        result = super().complete(messages, remaining, **kwargs)
        data = json.loads(result["content"])
        for request in data["requests"]:
            request["reset_order_context"] = self.reset_order_context
            request["reference_confirmed"] = self.reference_confirmed
        return {"content": json.dumps(data)}


def ask(client, conversation, text):
    response = send(client, conversation, text, uuid.uuid4().hex)
    assert response.status_code == 200, response.text
    return response.json()["message"]


def prepare(client, app, settings):
    account = client.get("/api/v1/auth/me").json()
    orders = OrderRepository(app.state.session_factory)
    for code in ["MAY-1001", "MAY-1002"]:
        orders.assign(code, account["email"], True)
    model = MemoryClient([("order_status", None, ["MAY-1001"], "requested")])
    install(app, bounded(app, settings, model))
    return new_conversation(client, "cloudflare"), model


def metadata(model):
    return json.loads(model.calls[-1][-2]["content"])["dialogue_state"]


def test_policy_interlude_keeps_order_and_followup_reads_fresh_data(client, app, settings):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [("policy", "shipping", [], "requested")]
    ask(client, cid, "Phí giao hàng bao nhiêu?")
    with write_transaction(app.state.session_factory) as session:
        order = session.get(Order, "MAY-1001")
        order.status = "Đã giao hàng"
        order.revision += 1
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    answer = ask(client, cid, "Đơn đó khi nào đến?")
    assert "MAY-1001: Đã giao hàng" in answer["content"]
    assert metadata(model)["order_code"] == "MAY-1001"
    assert metadata(model)["policy_topic"] == "shipping"
    assert len(answer["sources"]) == 1


def test_pending_order_survives_policy_and_accepts_later_code(client, app, settings):
    cid, model = prepare(client, app, settings)
    model.decisions = [("order_status", None, [], "requested")]
    assert "mã đơn" in ask(client, cid, "Đơn của tôi đến đâu?")["content"]
    model.decisions = [("policy", "shipping", [], "requested")]
    ask(client, cid, "Phí giao hàng bao nhiêu?")
    model.decisions = [("order_status", None, ["MAY-1002"], "requested")]
    answer = ask(client, cid, "MAY-1002")
    assert metadata(model)["awaiting_order"] is True
    assert "Đơn MAY-1002:" in answer["content"]
    with app.state.session_factory() as session:
        turn = session.scalar(
            select(Turn).where(Turn.conversation_id == cid).order_by(Turn.created_at.desc())
        )
        state = json.loads(turn.reply_plan_json)["dialogue_state"]
    assert state["awaiting_order"] is False and state["order_code"] == "MAY-1002"


def test_multiple_requested_orders_keep_choices_through_policy_then_select(client, app, settings):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [("order_status", None, ["MAY-1001", "MAY-1002"], "requested")]
    reply = ask(client, cid, "Tra cả MAY-1001 và MAY-1002")
    assert not reply["sources"] and all(
        code in reply["content"] for code in ["MAY-1001", "MAY-1002"]
    )
    model.decisions = [("policy", "returns", [], "requested")]
    ask(client, cid, "Điều kiện đổi trả thế nào?")
    model.decisions = [("order_status", None, ["MAY-1001", "MAY-1002"], "requested")]
    reply = ask(client, cid, "Đơn đó tới đâu?")
    assert metadata(model)["order_code"] is None
    assert not reply["sources"] and "MAY-1001, MAY-1002" in reply["content"]
    model.decisions = [("order_status", None, ["MAY-1002"], "requested")]
    reply = ask(client, cid, "Đơn thứ hai nhé")
    assert "Đơn MAY-1002:" in reply["content"]
    assert [
        row["origin"] for row in json.loads(model.calls[-1][-1]["content"])["order_candidates"]
    ] == ["customer_reference", "customer_reference"]


@pytest.mark.parametrize(
    "kind,text",
    [
        ("thanks", "Cảm ơn"),
        ("smalltalk", "Hôm nay vui quá"),
        ("unsupported", "Ngày mai trời thế nào?"),
    ],
)
def test_intervening_messages_do_not_discard_order_after_fixed_turn_count(
    client, app, settings, kind, text
):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [(kind, None, [], "requested")]
    for _ in range(4):
        assert not ask(client, cid, text)["sources"]
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    assert "Đơn MAY-1001:" in ask(client, cid, "Vậy đơn đó tới đâu?")["content"]


def test_explicit_reset_clears_order_without_treating_negated_cancel_as_reset(
    client, app, settings
):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [("acknowledgment", None, [], "requested")]
    ask(client, cid, "Đừng hủy đơn nhé")
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    assert "Đơn MAY-1001:" in ask(client, cid, "Đơn đó tới đâu?")["content"]
    model.decisions = [("acknowledgment", None, [], "requested")]
    model.reset_order_context = True
    ask(client, cid, "Bỏ qua đơn đó, tôi không hỏi nữa")
    model.reset_order_context = False
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    assert "mã đơn" in ask(client, cid, "Đơn đó tới đâu?")["content"]
    assert metadata(model)["order_code"] is None


def test_different_or_malformed_order_does_not_reuse_previous_target(client, app, settings):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [("order_status", None, [], "requested")]
    ask(client, cid, "Tôi muốn tra đơn khác")
    assert metadata(model)["order_code"] == "MAY-1001"
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    assert "mã đơn" in ask(client, cid, "Đơn đó thì sao?")["content"]
    ask(client, cid, "Tra MAY-1001")
    model.decisions = [("order_status", None, [], "requested")]
    ask(client, cid, "Tra MAY-10010")
    assert not json.loads(model.calls[-1][-1]["content"])["order_candidates"]
    assert "mã đơn" in ask(client, cid, "Đơn đó khi nào đến?")["content"]


def test_old_order_asks_targeted_confirmation_then_rechecks_access(
    client, app, settings, monkeypatch
):
    clock = [100000.0]
    monkeypatch.setattr(dialogue_context, "time", SimpleNamespace(time=lambda: clock[0]))
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    clock[0] += settings.order_context_ttl_seconds + 1
    reply = ask(client, cid, "Đơn đó khi nào đến?")
    assert "vẫn đang hỏi đơn MAY-1001" in reply["content"] and not reply["sources"]
    assert metadata(model)["requires_order_confirmation"] is True
    model.decisions = [("policy", "shipping", [], "requested")]
    ask(client, cid, "Phí giao hàng thế nào?")
    model.decisions = [("order_status", None, ["MAY-1001"], "requested")]
    model.reference_confirmed = True
    app.state.services.auth.users.create("revoked@example.com", "unused-test-hash")
    OrderRepository(app.state.session_factory).assign("MAY-1001", "revoked@example.com", True)
    reply = ask(client, cid, "Đúng đơn đó")
    assert metadata(model)["awaiting_order_confirmation"] is True
    assert not reply["sources"] and "chưa tìm thấy" in reply["content"]


def test_explicit_current_code_confirms_old_reference_without_extra_question(
    client, app, settings, monkeypatch
):
    clock = [100000.0]
    monkeypatch.setattr(dialogue_context, "time", SimpleNamespace(time=lambda: clock[0]))
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    clock[0] += settings.order_context_ttl_seconds + 1
    reply = ask(client, cid, "Tra lại MAY-1001")
    assert "Đơn MAY-1001:" in reply["content"] and len(reply["sources"]) == 1


def test_model_cannot_claim_confirmation_without_backend_waiting_for_it(client, app, settings):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")
    model.reference_confirmed = True
    reply = ask(client, cid, "Đơn đó tới đâu?")
    assert not reply["sources"] and "chưa xử lý được" in reply["content"]


def test_context_reset_cannot_be_combined_with_reading_old_reference(client, app, settings):
    cid, model = prepare(client, app, settings)
    ask(client, cid, "Tra MAY-1001")

    class ConflictingReset(MemoryClient):
        def complete(self, messages, remaining, **kwargs):
            result = super().complete(messages, remaining, **kwargs)
            data = json.loads(result["content"])
            data["requests"][0]["reset_order_context"] = True
            return {"content": json.dumps(data)}

    conflicting = ConflictingReset(
        [
            ("acknowledgment", None, [], "requested"),
            ("order_status", None, ["MAY-1001"], "requested"),
        ]
    )
    install(app, bounded(app, settings, conflicting))
    reply = ask(client, cid, "Bỏ qua đơn đó, không tra nữa")
    assert not reply["sources"]
    with app.state.session_factory() as session:
        turn = session.scalar(
            select(Turn).where(Turn.conversation_id == cid).order_by(Turn.created_at.desc())
        )
        assert json.loads(turn.reply_plan_json)["dialogue_state"]["order_code"] is None
        assert json.loads(turn.trace_json)["classification_status"] == "partial"
