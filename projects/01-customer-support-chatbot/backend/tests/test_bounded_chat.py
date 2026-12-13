"""Kiểm luồng M4 trên nguồn DB và phiên thật; model mô phỏng chỉ trả intent."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from conftest import new_conversation, send
from sqlalchemy import select
from support_chat.database import write_transaction
from support_chat.domain.errors import ProviderError
from support_chat.domain.reply_plan import ReplyBlock, ReplyPlan
from support_chat.domain.support_intents import SupportIntent, SupportIntentPlan
from support_chat.repositories.models import Conversation, Order, Policy, Turn
from support_chat.repositories.orders import OrderRepository
from support_chat.services.bounded_chat import BoundedChatProvider
from support_chat.services.inference_limits import InferenceLimiter
from support_chat.services.reply_validator import ReplyValidator


class IntentClient:
    def __init__(self, requests=None, hook=None, raw=None):
        self.requests = requests or [("policy", "returns")]
        self.hook = hook
        self.raw = raw
        self.calls = []

    def complete(self, messages, remaining, **kwargs):
        self.calls.append((messages, kwargs))
        observation = kwargs["observation"]
        observation.update(request_sent=True, usage={"total_tokens": 70})
        if self.hook:
            self.hook()
        current = json.loads(messages[-1]["content"])
        content = (
            self.raw
            if self.raw is not None
            else json.dumps(
                {
                    "requests": [
                        {
                            "kind": kind,
                            "topic": topic,
                            "evidence_ids": [row["id"] for row in current["fragments"]],
                            "order_refs": [row["id"] for row in current["order_candidates"]]
                            if kind == "order_status"
                            else [],
                            "disposition": "requested",
                            "reset_order_context": False,
                            "reference_confirmed": False,
                        }
                        for kind, topic in self.requests
                    ]
                },
                ensure_ascii=False,
            )
        )
        return {"role": "assistant", "content": content}


def bounded(app, settings, model=None, limiter=None):
    return BoundedChatProvider(
        model or IntentClient(),
        app.state.services.policies,
        OrderRepository(app.state.session_factory),
        settings,
        limiter,
    )


def install(app, provider):
    app.state.services.chat.providers["cloudflare"] = provider


def history(question, *previous):
    return [{"role": "user", "content": content} for content in (*previous, question)]


def test_one_call_dynamic_catalogue_no_source_data_sent_to_model(app, settings, actor):
    model = IntentClient()
    reply = bounded(app, settings, model).reply(
        history("Tôi nghe đổi trả 30 ngày phải không?"), actor
    )
    assert "7 ngày" in reply.content and "30 ngày" not in reply.content
    assert len(model.calls) == reply.model_rounds == 1
    request = json.dumps(model.calls[0], ensure_ascii=False)
    assert "7 ngày" not in request and "289000" not in request and "linh@example.com" not in request
    assert reply.reply_plan["blocks"][0]["kind"] == "policy"
    assert reply.trace["model_calls"] == 1 and reply.trace["usage"]["total_tokens"] == 70


@pytest.mark.parametrize(
    "raw",
    [
        "Đổi trả trong 30 ngày.",
        '{"requests":[{"kind":"policy","topic":"draft","evidence":"Đổi trả?"}]}',
        '{"requests":[{"kind":"policy","topic":"returns","evidence":"không có trong câu"}]}',
        '{"requests":[{"kind":"policy","topic":"returns","evidence":"Đổi trả?","answer":"30 ngày"}]}',
        '{"requests":[{"kind":"order_status","topic":null,"evidence":"Đổi trả?","order_code":"MAY-1001"}]}',
    ],
)
def test_invalid_model_output_does_not_read_sources_or_repair(app, settings, actor, raw):
    model = IntentClient(raw=raw)
    provider = bounded(app, settings, model)
    reply = provider.reply(history("Đổi trả?"), actor)
    assert reply.reply_plan["blocks"][0]["template_code"] == "processing_failure"
    assert reply.trace.get("recovery_code") == "invalid_intent_plan" or reply.trace.get(
        "rejected_requests"
    )
    assert reply.trace["classification_status"] in {"processing_fallback", "partial"}
    assert reply.trace["model_calls"] == 1 and reply.trace["tool_calls"] == 0
    assert reply.sources == [] and "30 ngày" not in reply.content
    assert len(model.calls) == 1


def test_missing_order_code_still_answers_independent_policy(app, settings, actor):
    model = IntentClient([("order_status", None), ("policy", "returns")])
    reply = bounded(app, settings, model).reply(
        history("Đơn của tôi ở đâu và đổi trả thế nào?"), actor
    )
    assert [b["status"] for b in reply.reply_plan["blocks"]] == ["needs_input", "answered"]
    assert "mã đơn" in reply.content and "7 ngày" in reply.content
    assert reply.tool_calls == 1


def test_order_snapshot_uses_prior_customer_code_not_assistant_guess(app, settings, actor):
    provider = bounded(app, settings, IntentClient([("order_status", None)]))
    reply = provider.reply(
        [
            {"role": "user", "content": "Kiểm tra MAY-1001"},
            {
                "role": "assistant",
                "content": "Đã tra đơn",
                "dialogue_state": {"order_code": "MAY-1001"},
            },
            {"role": "user", "content": "Vậy bao giờ nhận được?"},
        ],
        actor,
    )
    assert "MAY-1001" in reply.content and "289.000đ" in reply.content
    assert "giờ Việt Nam" in reply.content and reply.sources[0]["fetched_at"]
    fabricated = [
        {"role": "assistant", "content": "Đơn của bạn MAY-1001"},
        {"role": "user", "content": "Đơn của tôi ở đâu?"},
    ]
    assert provider.reply(fabricated, actor).reply_plan["blocks"][0]["status"] == "needs_input"
    invalid = provider.reply(history("MAY-10010 ở đâu?", "MAY-1001"), actor)
    assert invalid.reply_plan["blocks"][0]["status"] == "needs_input"


def test_inaccessible_order_does_not_reveal_existence(app, settings, actor):
    provider = bounded(app, settings, IntentClient([("order_status", None)]))
    hidden = provider.reply(history("Tra MAY-1002"), actor)
    absent = provider.reply(history("Tra MAY-9999"), actor)
    assert hidden.content == absent.content and hidden.sources == absent.sources == []


def test_multiple_codes_request_clarification_without_guessing(app, settings, actor):
    reply = bounded(app, settings, IntentClient([("order_status", None)])).reply(
        history("MAY-1001 và MAY-1002 ở đâu?"), actor
    )
    assert reply.tool_calls == 0 and not reply.sources
    assert reply.reply_plan["blocks"][0]["template_code"] == "ask_single_order"


def test_all_policies_fit_one_intent_block_without_omitting_sections(app, settings, actor):
    reply = bounded(app, settings, IntentClient([("policy", "all")])).reply(
        history("Cho tôi chính sách cửa hàng"), actor
    )
    assert len(reply.reply_plan["blocks"]) == 1
    assert len(reply.sources[0]["items"]) == 4
    assert len(reply.reply_plan["blocks"][0]["section_ids"]) == 4


def test_published_policy_changes_before_finalize_fail_without_assistant(client, app, settings):
    provider = bounded(app, settings)

    class ChangedBeforeCommit:
        def reply(self, rows, actor=None):
            reply = provider.reply(rows, actor)
            with write_transaction(app.state.session_factory) as session:
                policy = session.get(Policy, "returns")
                policy.published_revision = None
            return reply

    install(app, ChangedBeforeCommit())
    conversation = new_conversation(client, "cloudflare")
    result = send(client, conversation)
    assert result.status_code == 503 and result.json()["error"]["code"] == "source_changed"
    detail = client.get(f"/api/v1/conversations/{conversation}").json()
    assert len(detail["messages"]) == 1 and detail["messages"][0]["turn_status"] == "failed"


def test_order_status_change_after_read_keeps_timestamped_snapshot(client, app, settings):
    user = client.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", user["email"], True)
    provider = bounded(app, settings, IntentClient([("order_status", None)]))

    class UpdatedBeforeCommit:
        def reply(self, rows, actor=None):
            result = provider.reply(rows, actor)
            with write_transaction(app.state.session_factory) as session:
                session.get(Order, "MAY-1001").status = "Đã giao hàng"
            return result

    install(app, UpdatedBeforeCommit())
    response = send(client, new_conversation(client, "cloudflare"), "MAY-1001 ở đâu?")
    assert response.status_code == 200
    assert "Đang giao hàng" in response.json()["message"]["content"]
    assert "Cập nhật lúc" in response.json()["message"]["content"]


def test_changed_order_owner_before_finalize_blocks_snapshot(client, app, settings):
    user = client.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", user["email"], True)
    provider = bounded(app, settings, IntentClient([("order_status", None)]))

    class Reassigned:
        def reply(self, rows, actor=None):
            result = provider.reply(rows, actor)
            with write_transaction(app.state.session_factory) as session:
                session.get(Order, "MAY-1001").customer_id = None
            return result

    install(app, Reassigned())
    result = send(client, new_conversation(client, "cloudflare"), "MAY-1001 ở đâu?")
    assert result.status_code == 503 and result.json()["error"]["code"] == "source_access_changed"


def test_api_persists_plan_trace_and_replays_without_new_inference(client, app, settings):
    model = IntentClient()
    install(app, bounded(app, settings, model))
    conversation = new_conversation(client, "cloudflare")
    first = send(client, conversation)
    assert first.status_code == 200
    assert send(client, conversation).json()["replayed"]
    assert len(model.calls) == 1
    with app.state.session_factory() as session:
        turn = session.scalar(select(Turn).where(Turn.conversation_id == conversation))
        assert json.loads(turn.reply_plan_json)["blocks"][0]["source_id"]
        trace = json.loads(turn.trace_json)
        assert trace["workflow"] == "support.bounded.6" and trace["model_calls"] == 1
        assert "password" not in turn.trace_json and "Đổi trả" not in turn.trace_json


def test_action_endpoint_does_not_call_model_and_retry_keeps_action(client, app):
    user = client.get("/api/v1/auth/me").json()
    OrderRepository(app.state.session_factory).assign("MAY-1001", user["email"], True)
    conversation = new_conversation(client)
    path = f"/api/v1/conversations/{conversation}/actions"
    body = {"order_code": "MAY-1001", "request_id": "action-test-001"}
    first = client.post(path, json=body)
    assert first.status_code == 200, first.text
    assert first.json()["message"]["model_rounds"] == 0
    assert first.json()["message"]["action"] == {"order_code": "MAY-1001"}
    assert client.post(path, json=body).json()["replayed"]
    assert client.post(path, json={**body, "content": "và chính sách"}).status_code == 422
    text = send(client, conversation, "Tra trạng thái đơn MAY-1001", "action-test-001")
    assert text.status_code == 409


def test_inference_limit_is_shared_and_released_after_failure(app, settings, actor):
    entered, release = Event(), Event()

    def hold():
        entered.set()
        assert release.wait(5)

    limiter = InferenceLimiter(1)
    provider = bounded(app, settings, IntentClient(hook=hold), limiter)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(provider.reply, history("Đổi trả?"), actor)
        assert entered.wait(3)
        try:
            with pytest.raises(ProviderError) as error:
                provider.reply(history("Đổi trả?"), actor)
            assert error.value.code == "model_busy"
        finally:
            release.set()
        assert pending.result().content
    assert limiter.active == set()
    reply = bounded(app, settings, IntentClient(raw="invalid"), limiter).reply(
        history("Đổi trả?"), actor
    )
    assert reply.trace["classification_status"] in {"processing_fallback", "partial"}
    assert limiter.active == set()


def test_catalogue_budget_is_explicit_without_silent_truncation(app, settings, actor):
    provider = bounded(app, settings, IntentClient())
    provider.policies = type(
        "Catalogue",
        (),
        {
            "published": lambda self: [
                {"id": str(i), "title": "A", "sections": []} for i in range(33)
            ]
        },
    )()
    with pytest.raises(ProviderError) as error:
        provider.reply(history("Chính sách?"), actor)
    assert error.value.code == "catalogue_too_large" and not provider.client.calls


def test_validator_rejects_invented_or_wrong_source(app, settings, actor):
    intents = SupportIntentPlan(
        requests=[SupportIntent(kind="policy", topic="returns", evidence="Đổi trả?")]
    )
    plan = ReplyPlan(
        blocks=[
            ReplyBlock(
                intent_index=0,
                kind="policy",
                status="answered",
                source_id="invented",
                section_ids=["overview"],
            )
        ]
    )
    with pytest.raises(ProviderError, match="nguồn"):
        ReplyValidator().validate(plan, intents, {}, [])


def test_bot_epoch_prevents_old_reply_after_mode_changed(client, app, settings):
    provider = bounded(app, settings)

    class OldReply:
        def reply(self, rows, actor=None):
            result = provider.reply(rows, actor)
            with write_transaction(app.state.session_factory) as session:
                conversation = session.scalar(
                    select(Conversation).where(Conversation.customer_id == actor.user_id)
                )
                conversation.bot_epoch += 2
            return result

    install(app, OldReply())
    result = send(client, new_conversation(client, "cloudflare"))
    assert result.status_code == 409 and result.json()["error"]["code"] == "stale_attempt"


def test_deadline_after_inference_prevents_any_source_read(app, settings, actor, monkeypatch):
    from types import SimpleNamespace

    from support_chat.services import bounded_chat

    clock = [0.0]
    monkeypatch.setattr(bounded_chat, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    model = IntentClient(hook=lambda: clock.__setitem__(0, 46.0))
    with pytest.raises(ProviderError) as error:
        bounded(app, settings, model).reply(history("Đổi trả?"), actor)
    assert error.value.code == "provider_timeout"
    assert error.value.trace["model_calls"] == 1 and error.value.trace["tool_calls"] == 0


def test_no_omitted_policy_sections_can_pass_validator(app, settings, actor):
    reply = bounded(app, settings).reply(history("Đổi trả?"), actor)
    plan = ReplyPlan.model_validate(reply.reply_plan)
    plan.blocks[0].section_ids = []
    intents = SupportIntentPlan(
        requests=[SupportIntent(kind="policy", topic="returns", evidence="Đổi trả?")]
    )
    with pytest.raises(ProviderError):
        ReplyValidator().validate(plan, intents, {s["source_id"]: s for s in reply.sources}, [])


def test_invalid_classification_is_saved_as_clarification_and_replayed(client, app, settings):
    model = IntentClient(raw="Đổi trả 30 ngày")
    install(app, bounded(app, settings, model))
    conversation = new_conversation(client, "cloudflare")
    result = send(client, conversation)
    assert result.status_code == 200
    assert "Mây chưa xử lý được" in result.json()["message"]["content"]
    assert send(client, conversation).json()["replayed"] is True
    assert len(model.calls) == 1
    with app.state.session_factory() as session:
        turn = session.scalar(select(Turn).where(Turn.conversation_id == conversation))
        trace = json.loads(turn.trace_json)
        assert turn.status == "completed" and trace["model_calls"] == 1
        assert turn.error_code is None and trace["recovery_code"] == "invalid_intent_plan"
        assert "30 ngày" not in turn.trace_json
        assert turn.sources_json == "[]"


def test_newly_published_topic_is_available_without_restarting(app, settings, actor):
    import uuid

    from support_chat.repositories.models import PolicyRevision
    from support_chat.repositories.sessions import timestamp

    with write_transaction(app.state.session_factory) as session:
        session.add(Policy(code="warranty", revision=1, published_revision=1))
        session.flush()
        session.add(
            PolicyRevision(
                id=uuid.uuid4().hex,
                policy_code="warranty",
                number=1,
                title="Bảo hành",
                sections_json=json.dumps(
                    [{"id": "duration", "title": "Thời hạn", "content": "Bảo hành 12 tháng."}]
                ),
                created_at=timestamp(),
            )
        )
    model = IntentClient([("policy", "warranty")])
    reply = bounded(app, settings, model).reply(history("Chính sách bảo hành ra sao?"), actor)
    assert "12 tháng" in reply.content
    assert "warranty" in json.dumps(model.calls[0][1]["response_format"])


def test_busy_api_returns_retry_after_and_does_not_get_stuck(client, app, settings):
    entered, release = Event(), Event()

    def hold():
        entered.set()
        assert release.wait(5)

    provider = bounded(app, settings, IntentClient(hook=hold))
    install(app, provider)
    one = new_conversation(client, "cloudflare")
    two = new_conversation(client, "cloudflare")
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(send, client, one)
        assert entered.wait(3)
        try:
            busy = send(client, two)
            assert busy.status_code == 503 and busy.json()["error"]["code"] == "model_busy"
            assert busy.headers["Retry-After"] == "1"
        finally:
            release.set()
        assert running.result().status_code == 200
    assert provider.limiter.active == set()


def test_current_question_is_separate_from_already_processed_context(app, settings, actor):
    model = IntentClient()
    bounded(app, settings, model).reply(
        history("Tôi nghe đổi trả trong 30 ngày, có đúng không?", "Đơn của tôi ở đâu?"), actor
    )
    messages = model.calls[0][0]
    assert len(messages) == 3
    assert set(json.loads(messages[-1]["content"])) == {
        "current_question",
        "fragments",
        "order_candidates",
    }
    context = json.loads(messages[-2]["content"])
    assert context["reference_only_already_processed_context"] == ["Đơn của tôi ở đâu?"]
    assert "current_question" not in context


def test_rejected_previous_evidence_has_safe_reason_without_raw_model_data(app, settings, actor):
    model = IntentClient(
        raw='{"requests":[{"kind":"order_status","topic":null,"evidence":"Đơn của tôi ở đâu?"}]}'
    )
    reply = bounded(app, settings, model).reply(
        history("Tôi hỏi đổi trả thế nào?", "Đơn của tôi ở đâu?"), actor
    )
    assert reply.trace["intent_validation"] == "request_rejected"
    assert reply.trace["classification_status"] in {"processing_fallback", "partial"}
    assert not reply.sources and reply.tool_calls == 0
    assert "Đơn của tôi" not in json.dumps(reply.trace)


def test_order_context_hint_only_uses_customer_codes(app, settings, actor):
    model = IntentClient([("order_status", None)])
    provider = bounded(app, settings, model)
    provider.reply(
        [
            {"role": "user", "content": "Tra MAY-1001"},
            {
                "role": "assistant",
                "content": "Đã tra",
                "dialogue_state": {"order_code": "MAY-1001"},
            },
            {"role": "user", "content": "Thế bao giờ đơn đó giao tới?"},
        ],
        actor,
    )
    sent = json.loads(model.calls[-1][0][-2]["content"])
    assert sent["recent_order_reference_available"] is True
    provider.reply(
        [
            {"role": "assistant", "content": "MAY-1001"},
            {"role": "user", "content": "Đơn của tôi ở đâu?"},
        ],
        actor,
    )
    sent = json.loads(model.calls[-1][0][-2]["content"])
    assert sent["recent_order_reference_available"] is False
