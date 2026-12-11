import json

import httpx
import pytest

from support_chat.evaluation.benchmark import (
    execute_fixture,
    percentile,
    render_plan,
    run_benchmark,
    run_case,
)
from support_chat.evaluation.fixtures import CASES, ORDER, POLICIES
from support_chat.evaluation.schemas import ReplyPlan


def valid_plan(case):
    blocks = []
    if "order_status" in case["kinds"]:
        blocks.append({"kind": "order_status", "source_id": ORDER["source_id"]})
    if "policy" in case["kinds"]:
        blocks.append(
            {
                "kind": "policy",
                "source_id": POLICIES["returns"]["source_id"],
                "section_id": "conditions",
            }
        )
    if "clarification" in case["kinds"]:
        blocks.append({"kind": "clarification", "template_code": "ask_order_code"})
    if "unavailable" in case["kinds"]:
        blocks.append({"kind": "unavailable", "template_code": "outside_scope"})
    return {"blocks": blocks}


def handler(request):
    if request.url.path == "/api/version":
        return httpx.Response(200, json={"version": "test-version"})
    if request.url.path == "/api/tags":
        return httpx.Response(
            200, json={"models": [{"name": "test-model", "digest": "test-digest"}]}
        )
    if request.url.path == "/api/show":
        return httpx.Response(200, json={"capabilities": ["completion", "tools"]})
    if request.url.path == "/api/ps":
        return httpx.Response(200, json={"models": []})
    payload = json.loads(request.content)
    case = next(case for case in CASES if case["question"] == payload["messages"][1]["content"])
    message = {"role": "assistant", "content": ""}
    if "format" in payload:
        message["content"] = json.dumps(valid_plan(case))
    else:
        calls = []
        if "order_status" in case["kinds"]:
            calls.append(
                {"function": {"name": "get_order_status", "arguments": {"order_code": "MAY-1001"}}}
            )
        if "policy" in case["kinds"]:
            calls.append(
                {"function": {"name": "get_store_policy", "arguments": {"topic": "returns"}}}
            )
        message["tool_calls"] = calls
    return httpx.Response(200, json={"done": True, "message": message})


def test_two_phase_harness_covers_each_intent_and_counts_all_model_requests():
    observed = []
    with httpx.Client(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
    ) as client:
        report = run_benchmark(
            "http://127.0.0.1:11434",
            "test-model",
            repeats=3,
            client=client,
            on_result=observed.append,
        )
    assert report["gate_passed"] is True
    assert report["not_production_evaluation"] is True
    assert len(report["runs"]) == 16  # Lượt đầu + 5 ca warm × 3 lần.
    assert report["runs"][0]["sample"] == "cold"
    assert report["summary"]["http_model_calls"] == 32
    assert report["summary"]["warm_pass_rate"] == 1
    assert observed == report["runs"]
    multiple = next(row for row in report["runs"] if row["case_id"] == "multiple")
    assert "289000" in multiple["answer"] and "7 ngày" in multiple["answer"]


def test_one_smoke_repetition_cannot_satisfy_the_m0_gate():
    with httpx.Client(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
    ) as client:
        report = run_benchmark("http://127.0.0.1:11434", "test-model", repeats=1, client=client)
    assert report["summary"]["warm_pass_rate"] == 1
    assert report["gate_passed"] is False


def test_reply_without_source_is_blocked_after_one_repair_and_never_rendered():
    attempts = []

    def invalid(request):
        payload = json.loads(request.content)
        attempts.append(payload)
        message = {"role": "assistant", "content": ""}
        if "format" in payload:
            message["content"] = json.dumps(
                {
                    "blocks": [
                        {"kind": "policy", "source_id": "invented", "section_id": "conditions"}
                    ]
                }
            )
        return httpx.Response(200, json={"done": True, "message": message})

    with httpx.Client(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(invalid)
    ) as client:
        result = run_case(client, "test-model", CASES[1])
    assert len(attempts) == 3
    assert result["passed"] is False
    assert result["schema_valid"] is False
    assert "answer" not in result
    assert [trace["phase"] for trace in result["traces"]] == ["tools", "reply_plan", "repair"]


def test_fixture_tool_has_no_arbitrary_execution_or_invented_order_code():
    with pytest.raises(ValueError):
        execute_fixture("run_shell", {}, CASES[4]["question"])
    with pytest.raises(ValueError):
        execute_fixture("get_order_status", {"order_code": "MAY-1001"}, "Tôi chưa gửi mã")
    assert (
        execute_fixture("get_order_status", {"order_code": "MAY-2000"}, "MAY-2000")["found"]
        is False
    )


def test_renderer_rejects_business_numbers_or_wrong_source_type_from_model():
    with pytest.raises(ValueError):
        ReplyPlan.model_validate({"blocks": [{"kind": "policy", "days": 30}]})
    plan = ReplyPlan.model_validate(
        {
            "blocks": [
                {"kind": "policy", "source_id": ORDER["source_id"], "section_id": "conditions"}
            ]
        }
    )
    with pytest.raises(ValueError):
        render_plan(plan, {ORDER["source_id"]: ORDER})
    assert percentile([0.1, 1, 5, 10], 0.95) == 10


def test_model_absent_blocks_benchmark_instead_of_using_demo():
    with httpx.Client(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(ValueError, match="chưa có"):
            run_benchmark("http://127.0.0.1:11434", "missing-model", client=client)
