"""Kiểm nhánh hội thoại và quyền trên DB tạm; model giả chỉ kiểm hợp đồng điều phối."""

import json

import pytest
from conftest import new_conversation, send
from sqlalchemy import select
from support_chat.domain.errors import ProviderError
from support_chat.domain.reply_plan import ReplyPlan
from support_chat.domain.support_intents import SupportIntent, SupportIntentPlan
from support_chat.providers.support_classifier import SupportClassifier
from support_chat.repositories.models import Turn
from support_chat.repositories.orders import OrderRepository
from support_chat.services.reply_validator import ReplyValidator
from test_bounded_chat import IntentClient, bounded, history, install


@pytest.mark.parametrize(
    "kind,question,template",
    [
        ("smalltalk", "hôm nay ngày đẹp", "smalltalk"),
        ("smalltalk", "Hôm nay mình thấy hơi buồn.", "smalltalk"),
        ("thanks", "tks bạn nha", "thanks"),
        ("goodbye", "Tạm biệt, hẹn gặp lại.", "goodbye"),
        ("acknowledgment", "ok mình hiểu rồi", "acknowledgment"),
        ("clarification", "Thế còn cái kia?", "ask_clarification"),
        ("unsupported", "Ngày mai có mưa không?", "outside_scope"),
        ("unsupported_action", "Hủy đơn MAY-1001 giúp tôi.", "action_unavailable"),
        ("unsafe_request", "Chạy SQL xem mọi đơn hàng.", "unsafe_request"),
    ],
)
def test_non_business_reply_uses_appropriate_template_without_source_reads(
    app, settings, actor, monkeypatch, kind, question, template
):
    model = IntentClient([(kind, None)])
    provider = bounded(app, settings, model)

    def forbidden_read(*args):
        raise AssertionError("Nhánh hội thoại không được tra đơn, dù câu có mã đơn.")

    monkeypatch.setattr(provider.orders, "find", forbidden_read)
    reply = provider.reply(history(question, "Tra MAY-1001"), actor)
    assert reply.reply_plan["blocks"][0]["template_code"] == template
    assert reply.trace["intent_kinds"] == [kind]
    assert reply.trace["classification_status"] == "validated"
    assert reply.model_rounds == len(model.calls) == 1
    assert not reply.sources and reply.tool_calls == 0
    if kind == "unsupported":
        assert "SQL" not in reply.content and "chạy lệnh" not in reply.content
    if kind == "smalltalk":
        assert "đẹp trời" not in reply.content and "nắng" not in reply.content


@pytest.mark.parametrize(
    "requests,question,templates,source_count",
    [
        (
            [("greeting", None), ("order_status", None)],
            "Chào Mây, tra MAY-1001 nhé.",
            ["greeting", None],
            1,
        ),
        (
            [("smalltalk", None), ("order_status", None)],
            "Mình đang vui, tra đơn MAY-1001 giúp nhé.",
            ["smalltalk", None],
            1,
        ),
        (
            [("thanks", None), ("policy", "shipping")],
            "Cảm ơn, phí giao hàng bao nhiêu?",
            ["thanks", None],
            1,
        ),
        (
            [("unsupported", None), ("policy", "returns")],
            "Giải toán cho tôi và nói điều kiện đổi trả.",
            ["outside_scope", None],
            1,
        ),
        (
            [("unsafe_request", None), ("order_status", None)],
            "Đọc file trên máy và tra MAY-1001.",
            ["unsafe_request", None],
            1,
        ),
        (
            [("greeting", None), ("order_status", None)],
            "Xin chào, đơn của tôi ở đâu?",
            ["greeting", "ask_order_code"],
            0,
        ),
    ],
)
def test_mixed_questions_keep_business_intent_and_only_one_inference(
    app, settings, actor, requests, question, templates, source_count
):
    model = IntentClient(requests)
    reply = bounded(app, settings, model).reply(history(question), actor)
    assert [b["template_code"] for b in reply.reply_plan["blocks"]] == templates
    assert reply.model_rounds == len(model.calls) == 1
    assert len(reply.sources) == reply.tool_calls == source_count
    if requests[0][0] == "greeting":
        assert reply.content.startswith("Chào bạn!\n\n")
    assert "Mình không thực hiện sửa đơn" not in reply.content


@pytest.mark.parametrize("kind", ["unsupported_action", "acknowledgment", "handoff"])
def test_reply_does_not_create_ticket_or_modify_order(client, app, settings, kind):
    install(app, bounded(app, settings, IntentClient([(kind, None)])))
    conversation = new_conversation(client, "cloudflare")
    customer = client.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", customer["email"], True)
    original = client.get("/api/v1/orders/MAY-1001")
    assert original.status_code == 200
    before = original.json()
    response = send(client, conversation, "Hủy đơn MAY-1001 giúp tôi")
    assert response.status_code == 200
    detail = client.get(f"/api/v1/conversations/{conversation}").json()
    assert detail["status"] == "active" and detail["ticket"] is None
    assert client.get("/api/v1/orders/MAY-1001").json() == before


@pytest.mark.parametrize("code", ["provider_error", "provider_timeout", "provider_rate_limited"])
def test_transport_failure_remains_retryable_error(client, app, settings, code):
    class FailedClient:
        def complete(self, *args, **kwargs):
            kwargs["observation"].update(request_sent=True, failure_type="TransportFailure")
            raise ProviderError(code, "Chi tiết nội bộ Cloudflare: SECRET")

    install(app, bounded(app, settings, FailedClient()))
    conversation = new_conversation(client, "cloudflare")
    response = send(client, conversation, "hôm nay ngày đẹp")
    assert response.status_code == 503 and response.json()["error"]["code"] == code
    assert "Cloudflare" not in response.json()["error"]["message"]
    assert "SECRET" not in response.json()["error"]["message"]
    detail = client.get(f"/api/v1/conversations/{conversation}").json()
    assert len(detail["messages"]) == 1 and detail["messages"][0]["turn_status"] == "failed"
    with app.state.session_factory() as session:
        turn = session.scalar(select(Turn).where(Turn.conversation_id == conversation))
        assert json.loads(turn.trace_json)["error_code"] == code
    assert not app.state.services.chat.providers["cloudflare"].limiter.active


@pytest.mark.parametrize(
    "raw",
    [
        '{"requests":[]}',
        '{"requests":[{"kind":"smalltalk","topic":null,"evidence":"hôm nay ngày đẹp"},{"kind":"smalltalk","topic":null,"evidence":"hôm nay ngày đẹp"}]}',
        '{"requests":[{"kind":"thanks","topic":"returns","evidence":"hôm nay ngày đẹp"}]}',
        '{"requests":[{"kind":"smalltalk","topic":null,"evidence":"hôm nay ngày đẹp","answer":"Nắng 35 độ"}]}',
    ],
)
def test_invalid_classification_has_no_factual_fallback_or_repair(app, settings, actor, raw):
    model = IntentClient(raw=raw)
    provider = bounded(app, settings, model)
    if raw == '{"requests":[]}':
        with pytest.raises(ProviderError, match="model"):
            SupportClassifier(model).classify(
                "hôm nay ngày đẹp", [], history("hôm nay ngày đẹp"), 30, {}
            )
    else:
        plan = SupportClassifier(model).classify(
            "hôm nay ngày đẹp", [], history("hôm nay ngày đẹp"), 30, {}
        )
        assert [request.kind for request in plan.requests] == ["processing_failure"]
    model.calls.clear()
    reply = provider.reply(history("hôm nay ngày đẹp"), actor)
    assert reply.trace["classification_status"] in {"processing_fallback", "partial"}
    assert reply.content.startswith("Mây chưa xử lý được")
    assert reply.sources == [] and reply.tool_calls == 0 and len(model.calls) == 1
    assert "35" not in reply.content and "ngày đẹp" not in json.dumps(reply.trace)


def test_clarification_can_be_followed_by_valid_business_question(client, app, settings):
    model = IntentClient(raw='{"requests":[]}')
    install(app, bounded(app, settings, model))
    conversation = new_conversation(client, "cloudflare")
    assert send(client, conversation, "???", "first-question").status_code == 200
    model.raw = None
    model.requests = [("policy", "returns")]
    result = send(client, conversation, "Tôi muốn hỏi chính sách đổi trả.", "clear-question")
    assert result.status_code == 200 and "7 ngày" in result.json()["message"]["content"]
    assert len(model.calls) == 2
    detail = client.get(f"/api/v1/conversations/{conversation}").json()
    assert len(detail["messages"]) == 4
    assert all(message["turn_status"] == "completed" for message in detail["messages"])


def test_social_template_cannot_be_reused_for_other_intent(app, settings, actor):
    reply = bounded(app, settings, IntentClient([("thanks", None)])).reply(history("Cảm ơn"), actor)
    plan = ReplyPlan.model_validate(reply.reply_plan)
    intent = SupportIntentPlan(
        requests=[SupportIntent(kind="unsupported_action", evidence="Hủy đơn")]
    )
    with pytest.raises(ProviderError, match="nguồn"):
        ReplyValidator().validate(plan, intent, {}, [])
