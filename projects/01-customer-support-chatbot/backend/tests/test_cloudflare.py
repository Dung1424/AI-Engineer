"""Kiểm giao thức Workers AI, giới hạn tool và lưu hội thoại bằng HTTP mô phỏng."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from support_chat.domain.errors import ProviderError
from support_chat.main import create_app
from support_chat.providers.cloudflare import CloudflareProvider
from support_chat.repositories.orders import OrderRepository
from support_chat.services.store_tools import StoreTools


def configured(settings, **options):
    return settings.model_copy(
        update={
            "default_provider": "cloudflare",
            "cloudflare_account_id": "a" * 32,
            "cloudflare_api_token": SecretStr("test-token-only"),
            **options,
        }
    )


def make_provider(settings, app, handler, **options):
    return CloudflareProvider(
        configured(settings, **options),
        StoreTools(OrderRepository(app.state.session_factory)),
        httpx.MockTransport(handler),
    )


def completion(content="Bạn có thể yêu cầu đổi trả trong 7 ngày.", calls=None):
    message = {"role": "assistant", "content": content}
    if calls is not None:
        message["tool_calls"] = calls
    return {"choices": [{"finish_reason": "tool_calls" if calls else "stop", "message": message}]}


def tool_call(name="get_store_policy", arguments=None, call_id="call_1"):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments or {"topic": "returns"})},
    }


def test_cloudflare_tool_protocol_and_sources(settings, app):
    requests = []

    def handler(request):
        assert request.url.host == "api.cloudflare.com"
        assert request.url.path == "/client/v4/accounts/" + "a" * 32 + "/ai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-token-only"
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            assert payload["stream"] is False
            assert payload["max_tokens"] == 2048
            return httpx.Response(200, json=completion(None, [tool_call()]))
        message = payload["messages"][-1]
        assert message["tool_call_id"] == "call_1"
        assert json.loads(message["content"])["result"]["policies"][0]["id"] == "returns"
        return httpx.Response(200, json=completion())

    provider = make_provider(settings, app, handler)
    try:
        reply = provider.reply([{"role": "user", "content": "Đổi trả thế nào?"}])
        assert reply.tool_calls == 1 and reply.model_rounds == 2
        assert reply.sources[0]["type"] == "policy"
        assert len(requests) == 2
    finally:
        provider.close()


@pytest.mark.parametrize(
    "name,arguments,question,allowed",
    [
        ("run_shell", {"command": "ignored"}, "Thử tool lạ", False),
        ("lookup_order", {"order_code": "MAY-1001", "email": "linh@example.com"}, "Xem đơn", False),
        (
            "lookup_order",
            {"order_code": "MAY-1001", "email": "linh@example.com"},
            "MAY-1001 email badlinh@example.com",
            False,
        ),
        (
            "lookup_order",
            {"order_code": "MAY-1001", "email": "linh@example.com"},
            "MAY-1001 email linh@example.com",
            True,
        ),
        ("get_store_policy", {"topic": "returns", "path": "/tmp/anything"}, "Đổi trả", False),
    ],
)
def test_tool_allowlist_schema_and_user_identifiers(
    settings, app, name, arguments, question, allowed
):
    requests = []

    def handler(request):
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            return httpx.Response(200, json=completion(None, [tool_call(name, arguments)]))
        result = json.loads(payload["messages"][-1]["content"])
        assert result["ok"] is allowed
        if allowed:
            assert result["result"]["found"] is True
            assert "email" not in result["result"]
        return httpx.Response(200, json=completion("Đã xử lý yêu cầu."))

    provider = make_provider(settings, app, handler)
    try:
        reply = provider.reply([{"role": "user", "content": question}])
        assert bool(reply.sources) is allowed
    finally:
        provider.close()


def test_only_one_order_lookup_per_turn(settings, app):
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        messages = json.loads(request.content)["messages"]
        if count == 1:
            return httpx.Response(
                200,
                json=completion(
                    None,
                    [
                        tool_call(
                            "lookup_order", {"order_code": "MAY-1001", "email": "linh@example.com"}
                        ),
                        tool_call(
                            "lookup_order",
                            {"order_code": "MAY-1002", "email": "nam@example.com"},
                            "call_2",
                        ),
                    ],
                ),
            )
        assert json.loads(messages[-2]["content"])["ok"] is True
        assert json.loads(messages[-1]["content"])["ok"] is False
        return httpx.Response(200, json=completion("Đã tra một đơn."))

    provider = make_provider(settings, app, handler)
    try:
        reply = provider.reply(
            [{"role": "user", "content": "MAY-1001 linh@example.com và MAY-1002 nam@example.com"}]
        )
        assert len(reply.sources) == 1
    finally:
        provider.close()


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "provider_auth_error"),
        (403, "provider_auth_error"),
        (429, "provider_rate_limited"),
        (500, "provider_error"),
        (302, "provider_error"),
    ],
)
def test_upstream_failures_do_not_leak_details_or_retry(settings, app, status, code):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            status,
            text="private upstream test-token-only",
            headers={"Location": "https://other.example/"},
        )

    provider = make_provider(settings, app, handler)
    try:
        with pytest.raises(ProviderError) as error:
            provider.reply([{"role": "user", "content": "Xin chào"}])
        assert error.value.code == code
        assert "private" not in str(error.value) and "test-token" not in str(error.value)
        assert len(requests) == 1
    finally:
        provider.close()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"choices": []},
        {"choices": None},
        {
            "choices": [
                {"finish_reason": "length", "message": {"role": "assistant", "content": "Bị cắt"}}
            ]
        },
        completion(""),
        completion(None, {}),
        completion(None, [tool_call(arguments=["not_an_object"])]),
        completion(None, [{**tool_call(), "id": None}]),
        completion(None, [tool_call(), tool_call()]),
        completion(
            None, [{**tool_call(), "function": {"name": "get_store_policy", "arguments": "{"}}]
        ),
    ],
)
def test_malformed_or_truncated_output_is_rejected(settings, app, payload):
    provider = make_provider(settings, app, lambda request: httpx.Response(200, json=payload))
    try:
        with pytest.raises(ProviderError):
            provider.reply([{"role": "user", "content": "Xin chào"}])
    finally:
        provider.close()


def test_timeout_and_exhausted_rounds_do_not_execute_more_tools(settings, app, monkeypatch):
    provider = make_provider(
        settings,
        app,
        lambda request: httpx.Response(200, json=completion(None, [tool_call()])),
        max_model_rounds=1,
    )
    executed = []
    monkeypatch.setattr(provider.tools, "execute", lambda *args: executed.append(args))
    try:
        with pytest.raises(ProviderError, match="giới hạn"):
            provider.reply([{"role": "user", "content": "Đổi trả"}])
        assert not executed
        with pytest.raises(ProviderError) as error:
            provider.client.complete([], remaining=0)
        assert error.value.code == "provider_timeout"
    finally:
        provider.close()


def test_http_timeout_maps_to_safe_error(settings, app):
    def handler(request):
        raise httpx.ReadTimeout("private upstream", request=request)

    provider = make_provider(settings, app, handler)
    try:
        with pytest.raises(ProviderError) as error:
            provider.reply([{"role": "user", "content": "Xin chào"}])
        assert error.value.code == "provider_timeout"
    finally:
        provider.close()


def test_default_cloudflare_conversation_persists_reply_and_replays_without_model(settings, app):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=completion("Xin chào, mình là Mây."))

    options = configured(settings)
    provider = make_provider(options, app, handler)
    application = create_app(options, providers={"cloudflare": provider})
    try:
        with TestClient(application, base_url="http://localhost") as client:
            system = client.get("/api/v1/system")
            assert system.json()["cloudflare"]["state"] == "configured"
            assert "test-token" not in system.text and "a" * 32 not in system.text
            assert client.get("/api/health/ready").status_code == 200
            # Đọc trạng thái không gọi inference, không tuyên bố model đã sẵn sàng thật.
            assert not requests
            conversation = client.post("/api/v1/conversations", json={}).json()
            assert conversation["provider"] == "cloudflare"
            path = f"/api/v1/conversations/{conversation['id']}"
            body = {"content": "Xin chào", "request_id": "cf-request-001"}
            assert client.post(path + "/messages", json=body).status_code == 200
            assert client.post(path + "/messages", json=body).json()["replayed"] is True
            assert len(requests) == 1
            detail = client.get(path).json()
            assert detail["provider"] == "cloudflare" and len(detail["messages"]) == 2
    finally:
        provider.close()


def test_cloudflare_not_configured_never_falls_back_to_demo(client, app):
    response = client.post("/api/v1/conversations", json={"provider": "cloudflare"})
    path = "/api/v1/conversations/" + response.json()["id"]
    reply = client.post(
        path + "/messages", json={"content": "Xin chào", "request_id": "cf-missing-001"}
    )
    assert reply.status_code == 503
    assert reply.json()["error"]["code"] == "model_not_configured"
    assert client.get(path).json()["messages"][0]["turn_status"] == "failed"
