import json

import httpx
import pytest

from support_chat.domain.errors import ProviderError
from support_chat.providers.ollama import OllamaProvider
from support_chat.repositories.orders import OrderRepository
from support_chat.services.store_tools import StoreTools, verify_user_identifiers


def provider_for(settings, app, handler, **options):
    configured = settings.model_copy(update={"ollama_model": "test-tool-model", **options})
    return OllamaProvider(
        configured,
        StoreTools(OrderRepository(app.state.session_factory)),
        httpx.MockTransport(handler),
    )


def test_real_adapter_protocol_with_tool_result(settings, app, actor):
    requests = []

    def handler(request):
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            return httpx.Response(
                200,
                json={
                    "done": True,
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "get_store_policy",
                                    "arguments": {"topic": "returns"},
                                }
                            }
                        ],
                    },
                },
            )
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "role": "assistant",
                    "content": "Bạn có thể yêu cầu đổi trả trong 7 ngày.",
                },
            },
        )

    provider = provider_for(settings, app, handler)
    try:
        reply = provider.reply([{"role": "user", "content": "Đổi trả thế nào?"}], actor=actor)
        assert reply.tool_calls == 1 and reply.model_rounds == 2
        assert reply.sources[0]["type"] == "policy"
        assert requests[0]["stream"] is False and len(requests[0]["tools"]) == 2
        result = requests[1]["messages"][-1]
        assert result["role"] == "tool" and json.loads(result["content"])["ok"] is True
    finally:
        provider.close()


def test_business_answer_without_tool_evidence_must_be_rejected(settings, app, actor):
    def handler(request):
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {"role": "assistant", "content": "Đổi trả trong 30 ngày."},
            },
        )

    from support_chat.providers.ollama_client import OllamaClient
    from support_chat.services.bounded_chat import BoundedChatProvider

    configured = settings.model_copy(update={"ollama_model": "test-tool-model"})
    model = OllamaClient(configured, httpx.MockTransport(handler))
    provider = BoundedChatProvider(
        model, app.state.services.policies, OrderRepository(app.state.session_factory), configured
    )
    try:
        with pytest.raises(ProviderError):
            provider.reply(
                [{"role": "user", "content": "Được đổi trả trong bao lâu?"}], actor=actor
            )
    finally:
        model.close()


def test_unlisted_tool_is_never_executed(settings, app, actor):
    requests = []

    def handler(request):
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            return httpx.Response(
                200,
                json={
                    "done": True,
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {"function": {"name": "run_shell", "arguments": {"command": "ignored"}}}
                        ],
                    },
                },
            )
        assert json.loads(payload["messages"][-1]["content"])["ok"] is False
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {"role": "assistant", "content": "Mình chưa thể thực hiện yêu cầu này."},
            },
        )

    provider = provider_for(settings, app, handler)
    try:
        assert (
            provider.reply([{"role": "user", "content": "Thử tool lạ"}], actor=actor).sources == []
        )
    finally:
        provider.close()


@pytest.mark.parametrize("case", ["http", "timeout", "incomplete", "blank", "budget"])
def test_provider_errors_are_explicit_and_bounded(settings, app, case, actor):
    def handler(request):
        if case == "http":
            return httpx.Response(500, text="Thông tin nội bộ không trả client")
        if case == "timeout":
            raise httpx.ReadTimeout("private upstream details", request=request)
        if case == "incomplete":
            return httpx.Response(
                200, json={"done": False, "message": {"role": "assistant", "content": "Đang sinh"}}
            )
        if case == "blank":
            return httpx.Response(
                200, json={"done": True, "message": {"role": "assistant", "content": ""}}
            )
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [{"function": {"name": "get_store_policy", "arguments": {}}}],
                },
            },
        )

    provider = provider_for(settings, app, handler, max_model_rounds=2)
    try:
        with pytest.raises(ProviderError) as error:
            provider.reply([{"role": "user", "content": "Xin chào"}], actor=actor)
        assert "private" not in error.value.message and "nội bộ" not in error.value.message
        if case == "budget":
            assert error.value.code == "model_budget_exceeded"
    finally:
        provider.close()


def test_order_tool_uses_actor_and_returns_no_email(app, actor):
    tools = StoreTools(OrderRepository(app.state.session_factory))
    result = tools.execute("lookup_order", {"order_code": "MAY-1001"}, actor=actor)
    assert result.data["found"] is True and result.data["total"] == "289000"
    assert "email" not in result.data
    assert (
        tools.execute("lookup_order", {"order_code": "MAY-1002"}, actor=actor).data["found"]
        is False
    )
    with pytest.raises(ValueError):
        tools.execute(
            "lookup_order", {"order_code": "MAY-1001", "email": "linh@example.com"}, actor=actor
        )
    with pytest.raises(ValueError):
        tools.execute("get_store_policy", {"topic": "all", "path": "/tmp/anything"})


def test_model_cannot_invent_order_identifiers(settings, app, actor):
    provider = provider_for(settings, app, lambda request: httpx.Response(500))
    try:
        with pytest.raises(ValueError):
            verify_user_identifiers(
                {"order_code": "MAY-1001"},
                [{"role": "user", "content": "Tôi cần xem đơn"}],
            )
    finally:
        provider.close()


def test_identifiers_must_match_full_tokens(settings, app, actor):
    provider = provider_for(settings, app, lambda request: httpx.Response(500))
    try:
        with pytest.raises(ValueError):
            verify_user_identifiers(
                {"order_code": "MAY-1001"},
                [{"role": "user", "content": "MAY-10010"}],
            )
    finally:
        provider.close()
