import json

import httpx
import pytest
from conftest import start, wait
from fastapi.testclient import TestClient
from task_agent.config import Settings
from task_agent.domain.errors import AppError
from task_agent.domain.schemas import MAX_STEPS
from task_agent.main import create_app
from task_agent.providers.planner import CloudflarePlanner, DemoPlanner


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
                    "action_type": "reply_only",
                    "refund_amount_vnd": 0,
                    "rationale": "Một lý do đủ dài để kiểm tra.",
                    "customer_reply": "Phản hồi thử nghiệm không được gửi.",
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
        assert len([e for e in run["events"] if e["kind"] == "tool_call"]) == MAX_STEPS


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


def test_cloudflare_protocol_and_tool_calls(tmp_path):
    seen = []
    cf_settings = Settings(
        database_path=tmp_path / "tasks.sqlite3",
        checkpoint_path=tmp_path / "checkpoints.sqlite3",
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )

    def handler(request):
        body = json.loads(request.content)
        seen.append((str(request.url), body))
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "tool_calls": [{"name": "get_ticket", "arguments": {}}],
                },
            },
        )

    planner = CloudflarePlanner(cf_settings, httpx.MockTransport(handler))
    result = planner.next(
        {"ticket_id": "TK-1001", "goal": "Phân công ticket giúp tôi.", "observations": {}},
        {"model": "@cf/meta/llama-3.1-8b-instruct-fast"},
    )
    assert result == {"name": "get_ticket", "arguments": {}}
    assert "acc-test" in seen[0][0]
    assert {t["function"]["name"] for t in seen[0][1]["tools"]} == {
        "get_ticket",
        "stop_without_action",
    }


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"success": True, "result": {"response": "Đã tự xử lý xong."}}),
        httpx.Response(200, json={"success": False, "errors": [{"message": "secret"}]}),
        httpx.Response(500, text="Lỗi nội bộ có thông tin nhạy cảm"),
    ],
)
def test_cloudflare_no_fake_fallback(tmp_path, response):
    cf_settings = Settings(
        database_path=tmp_path / "tasks.sqlite3",
        checkpoint_path=tmp_path / "checkpoints.sqlite3",
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )
    planner = CloudflarePlanner(cf_settings, httpx.MockTransport(lambda _: response))
    with pytest.raises(AppError) as error:
        planner.next(
            {"ticket_id": "TK-1001", "goal": "Phân công.", "observations": {}},
            {"model": "@cf/meta/llama-3.1-8b-instruct-fast"},
        )
    assert error.value.status == 503
    assert "nhạy cảm" not in error.value.message
