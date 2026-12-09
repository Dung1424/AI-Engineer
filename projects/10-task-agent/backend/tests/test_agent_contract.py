import json

import httpx
import pytest
from conftest import start, wait
from fastapi.testclient import TestClient
from task_agent.domain.errors import AppError
from task_agent.main import create_app
from task_agent.providers.planner import DemoPlanner, OllamaPlanner


class RepeatingPlanner:
    def next(self, state, provider):
        return {"name": "get_ticket", "arguments": {}}


@pytest.mark.parametrize(
    "call,code",
    [
        ({"name": "run_shell", "arguments": {"command": "echo nope"}}, "tool_not_allowed"),
        ({"name": "get_ticket", "arguments": {"ticket_id": "TK-1002"}}, "tool_arguments"),
        (
            {
                "name": "propose_assignment",
                "arguments": {
                    "team_id": "billing",
                    "priority": "high",
                    "rationale": "Một lý do đủ dài để kiểm tra.",
                    "draft_note": "Ghi chú thử nghiệm không được ghi.",
                    "citation_ids": ["routing-v1", "priority-v1"],
                },
            },
            "missing_evidence",
        ),
    ],
)
def test_invalid_tool_calls_blocked(settings, call, code):
    class Planner:
        def next(self, state, provider):
            return call

    with TestClient(
        create_app(settings, lambda _: Planner()), base_url="http://localhost"
    ) as client:
        client.get("/api/workspace")
        rid, _ = start(client)
        run = wait(client, rid)
        assert run["status"] == "blocked" and run["receipt"] is None
        assert any(e["payload"].get("code") == code for e in run["events"])


def test_step_budget_enforced(settings):
    with TestClient(
        create_app(settings, lambda _: RepeatingPlanner()), base_url="http://localhost"
    ) as client:
        client.get("/api/workspace")
        rid, _ = start(client)
        run = wait(client, rid)
        assert run["status"] == "limited" and run["receipt"] is None
        assert len([e for e in run["events"] if e["kind"] == "tool_call"]) == 8


def test_provider_error_then_retry_does_not_redo_completed_tools(settings):
    failed = [False]

    class FlakyPlanner(DemoPlanner):
        def next(self, state, provider):
            if state.get("steps") == 1 and not failed[0]:
                failed[0] = True
                raise AppError("provider_unavailable", "Model thử nghiệm mất kết nối.", 503)
            return super().next(state, provider)

    with TestClient(
        create_app(settings, lambda _: FlakyPlanner()), base_url="http://localhost"
    ) as client:
        client.get("/api/workspace")
        rid, _ = start(client)
        run = wait(client, rid)
        assert (
            run["status"] == "failed"
            and len([e for e in run["events"] if e["kind"] == "tool_call"]) == 1
        )
        assert client.post(f"/api/runs/{rid}/retry").status_code == 202
        run = wait(client, rid)
        assert run["status"] == "awaiting_review"
        assert (
            len(
                [
                    e
                    for e in run["events"]
                    if e["kind"] == "tool_call" and e["payload"]["name"] == "get_ticket"
                ]
            )
            == 1
        )


def test_invalid_citation_is_rejected(settings):
    class Planner(DemoPlanner):
        def next(self, state, provider):
            call = super().next(state, provider)
            if call["name"] == "propose_assignment":
                call["arguments"]["citation_ids"] = ["invented-source"]
            return call

    with TestClient(
        create_app(settings, lambda _: Planner()), base_url="http://localhost"
    ) as client:
        client.get("/api/workspace")
        rid, _ = start(client)
        run = wait(client, rid)
        assert run["status"] == "blocked" and not run["proposal"]


def test_ollama_protocol_and_tool_results(settings):
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append(body)
        return httpx.Response(
            200,
            json={
                "message": {
                    "role": "assistant",
                    "tool_calls": [{"function": {"name": "get_ticket", "arguments": {}}}],
                }
            },
        )

    planner = OllamaPlanner(settings, httpx.MockTransport(handler))
    result = planner.next(
        {"messages": [{"role": "tool", "tool_name": "search_handbook", "content": "[]"}]},
        {"model": "test-model", "base_url": "http://localhost:11434"},
    )
    assert result == {"name": "get_ticket", "arguments": {}}
    assert seen[0]["model"] == "test-model" and seen[0]["stream"] is False
    assert len(seen[0]["tools"]) == 5 and seen[0]["messages"][-1]["tool_name"] == "search_handbook"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(
            200, json={"message": {"role": "assistant", "content": "Đã hoàn thành rồi."}}
        ),
        httpx.Response(200, json={"message": {"role": "assistant", "tool_calls": [{}, {}]}}),
        httpx.Response(500, text="Lỗi nội bộ có thông tin nhạy cảm"),
    ],
)
def test_ollama_no_fake_fallback(settings, response):
    planner = OllamaPlanner(settings, httpx.MockTransport(lambda _: response))
    with pytest.raises(AppError) as error:
        planner.next(
            {"messages": []}, {"model": "test-model", "base_url": "http://localhost:11434"}
        )
    assert error.value.status == 503
    assert "nhạy cảm" not in error.value.message
