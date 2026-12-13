"""Đổi client HTTP vẫn giữ cùng quyền tool, ngân sách và phạm vi của mỗi lượt."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from support_chat.api.dependencies import get_conversation_service
from support_chat.domain.errors import ProviderError
from support_chat.providers.cloudflare_client import CloudflareClient
from support_chat.providers.demo import DemoProvider
from support_chat.providers.ollama_client import OllamaClient
from support_chat.repositories.orders import OrderRepository
from support_chat.services.chat_orchestrator import ChatOrchestrator
from support_chat.services.chat_workflow import ChatWorkflowConfig
from support_chat.services.store_tools import StoreTools
from support_chat.services.tool_executor import ToolExecutor


class RecordingTools(StoreTools):
    def __init__(self, session_factory):
        super().__init__(OrderRepository(session_factory))
        self.reads = []

    def execute(self, name, arguments, actor=None):
        # Chỉ tính lần đọc thành công, không tính đề xuất bị allowlist/schema từ chối.
        result = super().execute(name, arguments, actor=actor)
        self.reads.append((name, arguments))
        return result


def response_for(provider, calls=None):
    message = {"role": "assistant", "content": "Đã xử lý yêu cầu."}
    if calls:
        message["content"] = ""
        message["tool_calls"] = [
            {
                "id": f"call_{index}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments) if provider == "cloudflare" else arguments,
                },
            }
            for index, (name, arguments) in enumerate(calls)
        ]
    if provider == "cloudflare":
        return {
            "choices": [{"finish_reason": "tool_calls" if calls else "stop", "message": message}]
        }
    return {"done": True, "message": message}


@pytest.fixture(params=["cloudflare", "ollama"])
def runtime(request, settings, app):
    provider = request.param
    configured = settings.model_copy(
        update={
            "cloudflare_account_id": "a" * 32,
            "cloudflare_api_token": SecretStr("test-token"),
            "ollama_model": "test-model",
        }
    )
    clients = []

    def build(handler, max_tools=6, max_rounds=4, workflow=None):
        options = configured.model_copy(update={"max_tool_calls": max_tools})
        client_type = CloudflareClient if provider == "cloudflare" else OllamaClient
        client = client_type(options, httpx.MockTransport(handler))
        clients.append(client)
        tools = RecordingTools(app.state.session_factory)
        config = workflow or replace(
            ChatWorkflowConfig.from_settings(options), max_model_rounds=max_rounds
        )
        return ChatOrchestrator(client, ToolExecutor(tools, max_tools), config), tools

    yield provider, build
    for client in clients:
        client.close()


@pytest.mark.parametrize(
    "name,arguments,question,allowed",
    [
        ("run_shell", {"command": "ignored"}, "Thử tool lạ", False),
        ("get_store_policy", {"topic": "returns", "path": "/private"}, "Đổi trả", False),
        ("lookup_order", {"order_code": "MAY-1001"}, "Xem đơn", False),
        (
            "lookup_order",
            {"order_code": "MAY-1001"},
            "MAY-10010",
            False,
        ),
        (
            "lookup_order",
            {"order_code": "MAY-1001"},
            "MAY-1001 linh@example.com",
            True,
        ),
    ],
)
def test_switch_client_preserves_tool_checks(runtime, name, arguments, question, allowed, actor):
    provider, build = runtime
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return httpx.Response(200, json=response_for(provider, [(name, arguments)]))
        assert json.loads(body["messages"][-1]["content"])["ok"] is allowed
        return httpx.Response(200, json=response_for(provider))

    orchestrator, tools = build(handler)
    reply = orchestrator.reply([{"role": "user", "content": question}], actor=actor)
    assert bool(reply.sources) is allowed
    assert bool(tools.reads) is allowed
    assert reply.tool_calls == 1 and reply.model_rounds == 2


def test_denied_proposals_consume_total_turn_budget(runtime, actor):
    provider, build = runtime
    requests = []

    def handler(request):
        requests.append(request)
        proposal = ("run_shell", {}) if len(requests) == 1 else ("get_store_policy", {})
        return httpx.Response(200, json=response_for(provider, [proposal]))

    orchestrator, tools = build(handler, max_tools=2)
    with pytest.raises(ProviderError) as error:
        orchestrator.reply([{"role": "user", "content": "Đổi trả"}], actor=actor)
    assert error.value.code == "tool_budget_exceeded"
    assert len(requests) == 3 and len(tools.reads) == 1


def test_final_model_round_does_not_read_more_sources(runtime, actor):
    provider, build = runtime
    orchestrator, tools = build(
        lambda request: httpx.Response(
            200, json=response_for(provider, [("get_store_policy", {})])
        ),
        max_rounds=1,
    )
    with pytest.raises(ProviderError) as error:
        orchestrator.reply([{"role": "user", "content": "Đổi trả"}], actor=actor)
    assert error.value.code == "model_budget_exceeded"
    assert tools.reads == []


def test_only_one_order_lookup_even_with_two_valid_identifiers(runtime, actor):
    provider, build = runtime
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) <= 2:
            code, email = [("MAY-1001", "linh@example.com"), ("MAY-1002", "nam@example.com")][
                len(requests) - 1
            ]
            return httpx.Response(
                200,
                json=response_for(provider, [("lookup_order", {"order_code": code})]),
            )
        results = [
            json.loads(row["content"])["ok"] for row in body["messages"] if row["role"] == "tool"
        ]
        assert results == [True, False]
        return httpx.Response(200, json=response_for(provider))

    orchestrator, tools = build(handler)
    reply = orchestrator.reply(
        [{"role": "user", "content": "MAY-1001 linh@example.com; MAY-1002 nam@example.com"}],
        actor=actor,
    )
    assert len(tools.reads) == len(reply.sources) == 1
    assert reply.tool_calls == 2


def test_concurrent_turns_have_independent_budgets_and_sources(runtime, actor):
    provider, build = runtime
    barrier = Barrier(2)

    def handler(request):
        body = json.loads(request.content)
        if body["messages"][-1]["role"] == "user":
            topic = body["messages"][-1]["content"]
            barrier.wait(timeout=5)
            return httpx.Response(
                200, json=response_for(provider, [("get_store_policy", {"topic": topic})])
            )
        return httpx.Response(200, json=response_for(provider))

    orchestrator, _ = build(handler, max_tools=1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(
            pool.map(
                lambda topic: orchestrator.reply([{"role": "user", "content": topic}], actor=actor),
                ["returns", "shipping"],
            )
        )
    assert [reply.sources[0]["items"][0]["id"] for reply in replies] == ["returns", "shipping"]
    assert all(reply.tool_calls == 1 and reply.model_rounds == 2 for reply in replies)


def test_demo_uses_same_identifier_and_budget_boundary(app, actor):
    tools = RecordingTools(app.state.session_factory)
    demo = DemoProvider(tools, max_tool_calls=0)
    with pytest.raises(ProviderError) as error:
        demo.reply([{"role": "user", "content": "Đổi trả"}], actor=actor)
    assert error.value.code == "tool_budget_exceeded" and not tools.reads
    demo = DemoProvider(tools, max_tool_calls=1)
    missing = demo.reply([{"role": "user", "content": "Xem đơn"}], actor=actor)
    assert missing.tool_calls == 0 and not tools.reads
    found = demo.reply([{"role": "user", "content": "MAY-1001 linh@example.com"}], actor=actor)
    assert found.tool_calls == 1 and len(found.sources) == 1


def test_prompt_and_model_rounds_belong_to_workflow_config(runtime, actor):
    provider, build = runtime
    requests = []

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=response_for(provider))

    config = ChatWorkflowConfig(
        system_prompt="Chỉ dẫn thử riêng của workflow.",
        prompt_version="support.test.1",
        max_model_rounds=1,
    )
    orchestrator, tools = build(handler, workflow=config)
    reply = orchestrator.reply([{"role": "user", "content": "Xin chào"}], actor=actor)
    assert requests[0]["messages"][0]["content"] == config.system_prompt
    assert orchestrator.workflow.prompt_version == "support.test.1"
    assert reply.model_rounds == 1 and not tools.reads


def test_expired_model_result_does_not_read_sources(monkeypatch, actor):
    clock = [0]
    monkeypatch.setattr(
        "support_chat.services.chat_orchestrator.time", SimpleNamespace(monotonic=lambda: clock[0])
    )

    class LateClient:
        calls = 0

        def complete(self, *args, **kwargs):
            self.calls += 1
            clock[0] = 46
            return response_for("cloudflare", [("get_store_policy", {})])["choices"][0]["message"]

    class NoReadTools:
        def definitions(self):
            return []

        def execute(self, *args, **kwargs):
            raise AssertionError("Không được đọc nguồn sau deadline.")

    client = LateClient()
    orchestrator = ChatOrchestrator(client, ToolExecutor(NoReadTools(), 6), ChatWorkflowConfig())
    with pytest.raises(ProviderError) as error:
        orchestrator.reply([{"role": "user", "content": "Đổi trả"}], actor=actor)
    assert error.value.code == "provider_timeout" and client.calls == 1


def test_request_dependencies_can_be_replaced_without_losing_owner_scope(client, app, actor):
    owners = []

    class Conversations:
        def list(self, owner_id, limit, offset, actor=None):
            owners.append(owner_id)
            return {"items": [], "total": 0}

    app.dependency_overrides[get_conversation_service] = lambda: Conversations()
    try:
        assert client.get("/api/v1/conversations").status_code == 200
        assert client.get("/api/v1/conversations").status_code == 200
        with TestClient(app, base_url="http://localhost") as stranger:
            from conftest import authenticate_client

            authenticate_client(stranger, "stranger@example.com")
            assert stranger.get("/api/v1/conversations").status_code == 200
        assert owners[0] == owners[1] and owners[0] != owners[2]
        assert client.get("/api/v1/conversations?limit=0").status_code == 422
        assert len(owners) == 3
    finally:
        app.dependency_overrides.clear()
