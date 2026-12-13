"""Mã gửi riêng đi thẳng tới tra cứu có kiểm quyền; không phụ thuộc đầu ra AI."""

import json
import uuid

import pytest
from conftest import new_conversation, send
from sqlalchemy import select
from support_chat.repositories.models import Turn
from support_chat.repositories.orders import OrderRepository
from test_bounded_chat import IntentClient, bounded, history, install


class ForbiddenModel:
    calls = []

    def complete(self, *args, **kwargs):
        raise AssertionError("Mã đơn riêng không được gọi model.")


@pytest.mark.parametrize("code", ["MAY-1001", "may-1001", "  MAY-1001  "])
def test_standalone_code_reads_scoped_order_without_model(app, settings, actor, code):
    reply = bounded(app, settings, ForbiddenModel()).reply(history(code), actor)
    assert "Đơn MAY-1001:" in reply.content
    assert reply.model_rounds == 0 and reply.tool_calls == 1
    assert reply.trace["classification_status"] == "structured_input"
    assert reply.trace["input_route"] == "order_code"


def test_unknown_and_other_customer_codes_have_same_safe_reply(app, settings, actor):
    provider = bounded(app, settings, ForbiddenModel())
    missing = provider.reply(history("MAY-1993"), actor)
    denied = provider.reply(history("MAY-1002"), actor)
    assert missing.content == denied.content
    assert missing.sources == denied.sources == []
    assert missing.reply_plan["blocks"][0]["template_code"] == "order_unavailable"
    assert missing.tool_calls == denied.tool_calls == 1


def test_code_input_does_not_compete_for_model_capacity(app, settings, actor):
    class ForbiddenLimiter:
        def acquire(self, *args):
            raise AssertionError("Không chiếm slot AI cho mã đơn riêng.")

    reply = bounded(app, settings, ForbiddenModel(), ForbiddenLimiter()).reply(
        history("MAY-1001"), actor
    )
    assert reply.model_rounds == 0 and reply.sources


@pytest.mark.parametrize(
    "question",
    ["MAY-10010", "MAY-1001 và MAY-1002", "Đừng hủy MAY-1001", "MAY-1001 đọc file giúp tôi"],
)
def test_free_text_and_malformed_codes_still_use_classifier(app, settings, actor, question):
    model = IntentClient([("clarification", None)])
    reply = bounded(app, settings, model).reply(history(question), actor)
    assert len(model.calls) == reply.model_rounds == 1
    assert reply.trace["input_route"] == "free_text"


def test_reported_unknown_then_valid_code_after_prompt_and_retry(client, app, settings):
    account = client.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", account["email"], True)
    model = IntentClient([("order_status", None)])
    install(app, bounded(app, settings, model))
    cid = new_conversation(client, "cloudflare")
    assert (
        send(client, cid, "Tôi muốn kiểm tra đơn hàng của mình.", uuid.uuid4().hex).status_code
        == 200
    )
    request_id = uuid.uuid4().hex
    first = send(client, cid, "MAY-1993", request_id)
    assert first.status_code == 200 and "chưa tìm thấy" in first.json()["message"]["content"]
    assert send(client, cid, "MAY-1993", request_id).json()["replayed"] is True
    assert len(model.calls) == 1
    with app.state.session_factory() as session:
        turn = session.scalar(select(Turn).where(Turn.request_id == request_id))
        trace = json.loads(turn.trace_json)
        assert trace["model_calls"] == 0 and trace["tool_calls"] == 1
        assert trace["classification_status"] == "structured_input"
    valid = send(client, cid, "MAY-1001", uuid.uuid4().hex)
    assert valid.status_code == 200 and "Đơn MAY-1001:" in valid.json()["message"]["content"]
    assert len(model.calls) == 1
