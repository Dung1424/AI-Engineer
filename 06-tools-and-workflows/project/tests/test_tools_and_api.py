import json
from dataclasses import replace
import httpx
import pytest
from fastapi.testclient import TestClient
from report_flow.agent_demo import ScriptedPlanner, OllamaPlanner, run_agent
from report_flow.api import create_app
from report_flow.config import DATA_DIR
from report_flow.errors import (
    PermanentToolError,
    TransientToolError,
    ProviderError,
    ToolTimeout,
)
from report_flow.executor import ToolExecutor
from report_flow.tools import REGISTRY, ToolContext


@pytest.mark.parametrize(
    "name,args,allowed",
    [
        ("run_shell", {}, set(REGISTRY)),
        ("aggregate_sales", {"group_by": "unknown"}, {"aggregate_sales"}),
        ("validate_sales", {"path": "/etc/passwd"}, {"validate_sales"}),
        ("render_report", {}, {"validate_sales"}),
    ],
)
def test_tool_allowlist_and_schema(name, args, allowed):
    with pytest.raises(PermanentToolError):
        ToolExecutor().execute(name, args, ToolContext(""), allowed, lambda *args: None)


def test_cooperative_timeout_and_attempt_limit():
    ticks = iter([0, 0, 1, 2, 2, 3])
    clock = lambda: next(ticks)

    def slow(context, args):
        context.check_deadline()

    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], handler=slow),
    }
    events = []
    with pytest.raises(ToolTimeout):
        ToolExecutor(registry, 2, 0.5, clock).execute(
            "validate_sales",
            {},
            ToolContext(""),
            {"validate_sales"},
            lambda kind, payload: events.append(kind),
        )
    assert events.count("tool_attempt") == 2


def test_write_effect_not_retried_or_executed():
    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], effect="write"),
    }
    with pytest.raises(PermanentToolError):
        ToolExecutor(registry).execute(
            "validate_sales",
            {},
            ToolContext(""),
            {"validate_sales"},
            lambda *args: None,
        )


def test_scripted_agent_facts_and_budget():
    result = run_agent(ScriptedPlanner())
    assert result["facts"]["total"] == "91.45" and result["tool_calls"] == 2
    assert run_agent(ScriptedPlanner(), max_turns=1)["stop_reason"] == "turn_budget"
    assert run_agent(ScriptedPlanner(), max_calls=1)["stop_reason"] == "tool_budget"


def test_agent_cannot_publish_and_loop_is_bounded():
    class Malicious:
        mode = "mock"

        def next(self, *args):
            return {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {"function": {"name": "publish_report", "arguments": {}}}
                ],
            }

    result = run_agent(Malicious(), max_turns=3, max_calls=2)
    assert result["stop_reason"] == "tool_budget" and result["facts"] is None
    assert not any(event["kind"] == "tool_succeeded" for event in result["trace"])


def test_ollama_adapter_contract_with_mock():
    def handler(request):
        data = json.loads(request.content)
        assert data["stream"] is False and len(data["tools"]) == 2
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "role": "assistant",
                    "content": "Mẫu không gọi tool",
                    "tool_calls": [],
                },
            },
        )

    planner = OllamaPlanner("test-model", transport=httpx.MockTransport(handler))
    assert run_agent(planner)["stop_reason"] == "model_finished"


def test_provider_error_no_fallback():
    with pytest.raises(ProviderError):
        run_agent(OllamaPlanner(model=""))


def test_api_end_to_end(tmp_path):
    with TestClient(create_app(tmp_path / "api.sqlite3")) as client:
        state = client.post("/runs", json={"request_key": "api-test-001"}).json()
        run_id = state["run_id"]
        duplicate = client.post("/runs", json={"request_key": "api-test-001"}).json()
        assert duplicate["run_id"] == run_id
        for _ in range(3):
            response = client.post(
                f"/runs/{run_id}/advance", json={"expected_version": state["version"]}
            )
            assert response.status_code == 200
            state = response.json()
        assert state["status"] == "awaiting_review"
        assert (
            client.post(
                f"/runs/{run_id}/advance", json={"expected_version": state["version"]}
            ).status_code
            == 409
        )
        state = client.post(
            f"/runs/{run_id}/review",
            json={
                "expected_version": state["version"],
                "decision": "approve",
                "report_sha256": state["draft"]["report_sha256"],
            },
        ).json()
        state = client.post(
            f"/runs/{run_id}/advance", json={"expected_version": state["version"]}
        ).json()
        assert state["status"] == "completed"
        assert client.get(f"/publications/{state['publication_id']}").status_code == 200
        assert client.get(f"/runs/{run_id}/events").status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"request_key": "a"},
        {"request_key": "valid-key", "path": "/etc/passwd"},
        {"request_key": "valid-key", "dataset_id": "other"},
    ],
)
def test_api_start_validation(tmp_path, payload):
    with TestClient(create_app(tmp_path / "api.sqlite3")) as client:
        assert client.post("/runs", json=payload).status_code == 422


def test_api_missing_and_stale(tmp_path):
    with TestClient(create_app(tmp_path / "api.sqlite3")) as client:
        assert client.get("/runs/missing").status_code == 404
        state = client.post("/runs", json={"request_key": "api-stale-001"}).json()
        assert (
            client.post(
                f"/runs/{state['run_id']}/advance", json={"expected_version": 99}
            ).status_code
            == 409
        )
        assert (
            client.post(
                f"/runs/{state['run_id']}/advance", json={"expected_version": True}
            ).status_code
            == 422
        )
