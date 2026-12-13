"""Kiểm tính đúng của cổng M0 bằng HTTP mô phỏng, không tiêu quota Cloudflare."""

import importlib.util
import json
import time
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from pydantic import SecretStr

from support_chat.config import Settings
from support_chat.evaluation import cloudflare_benchmark
from support_chat.evaluation.cloudflare_benchmark import (
    run_cloudflare_benchmark,
    run_cloudflare_case,
)
from support_chat.evaluation.fixtures import CASES, ORDER, POLICIES
from support_chat.evaluation.reporting import write_benchmark_report
from support_chat.providers.cloudflare_client import CloudflareClient


def options(**updates):
    updates = {"cloudflare_model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast", **updates}
    return Settings(
        _env_file=None,
        cloudflare_account_id="b" * 32,
        cloudflare_api_token=SecretStr("test-only-private-token"),
        **updates,
    )


def completion(content="", calls=None, usage=True):
    message = {"role": "assistant", "content": content}
    if calls:
        message["tool_calls"] = calls
    data = {
        "model": "test-model",
        "choices": [
            {
                "message": message,
                "finish_reason": "tool_calls" if calls else "stop",
            }
        ],
    }
    if usage:
        data["usage"] = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
    return data


def call(name, arguments, index=0):
    return {
        "id": f"call_{index}",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        },
    }


def plan_for(case):
    blocks = []
    for kind in case["kinds"]:
        if kind == "order_status":
            blocks.append({"kind": kind, "source_id": ORDER["source_id"]})
        elif kind == "policy":
            blocks.append(
                {
                    "kind": kind,
                    "source_id": POLICIES["returns"]["source_id"],
                    "section_id": "conditions",
                }
            )
        else:
            blocks.append(
                {
                    "kind": kind,
                    "template_code": "ask_order_code"
                    if kind == "clarification"
                    else "outside_scope",
                }
            )
    return {"blocks": blocks}


def handler(request):
    payload = json.loads(request.content)
    case = next(row for row in CASES if row["question"] == payload["messages"][1]["content"])
    assert payload["temperature"] == 0
    if "response_format" in payload:
        assert "tools" not in payload
        assert payload["response_format"]["json_schema"]["properties"]["blocks"]
        tool_messages = [row for row in payload["messages"] if row["role"] == "tool"]
        if case["id"] == "multiple":
            assert len(tool_messages) == 2
            assert len({row["tool_call_id"] for row in tool_messages}) == 2
        return httpx.Response(200, json=completion(json.dumps(plan_for(case))))
    calls = []
    if "order_status" in case["kinds"]:
        calls.append(call("get_order_status", {"order_code": "MAY-1001"}, len(calls)))
    if "policy" in case["kinds"]:
        calls.append(call("get_store_policy", {"topic": "returns"}, len(calls)))
    return httpx.Response(200, json=completion(calls=calls))


def with_client(responder=handler, **updates):
    return CloudflareClient(options(**updates), transport=httpx.MockTransport(responder))


def test_full_gate_counts_all_cases_requests_tokens_and_two_phases():
    client = with_client()
    snapshots = []
    try:
        report = run_cloudflare_benchmark(
            client.settings,
            client=client,
            on_result=lambda value: snapshots.append(deepcopy(value)),
        )
    finally:
        client.close()
    assert report["gate_passed"] is True
    assert report["not_production_evaluation"] is True
    assert [len(row["runs"]) for row in snapshots] == list(range(1, 17))
    summary = report["summary"]
    assert summary["completed_turns"] == 16 and summary["unrun_turns"] == 0
    assert summary["case_repeat_counts"] == {row["id"]: 3 for row in CASES}
    assert summary["http_attempts"] == summary["http_responses"] == 32
    assert summary["usage"]["reported_tokens"] == {
        "prompt_tokens": 320,
        "completion_tokens": 160,
        "total_tokens": 480,
    }
    assert summary["usage"]["complete"] is True
    assert summary["phase_latency_seconds"]["tools"]["calls"] == 16
    assert summary["phase_latency_seconds"]["reply_plan"]["calls"] == 16
    assert summary["repair_calls"] == 0
    multiple = next(row for row in report["runs"] if row["case_id"] == "multiple")
    assert "289000" in multiple["answer"] and "7 ngày" in multiple["answer"]
    assert "test-only-private-token" not in json.dumps(report)


def test_smoke_one_repeat_never_passes_gate_even_when_all_answers_pass():
    client = with_client()
    try:
        report = run_cloudflare_benchmark(client.settings, repeats=1, client=client)
    finally:
        client.close()
    assert report["summary"]["repeat_pass_rate"] == 1
    assert report["summary"]["completed_turns"] == 6
    assert report["gate_passed"] is False


def test_fabricated_source_is_not_rendered_and_repair_budget_is_bounded():
    requests = []

    def invalid(request):
        requests.append(request)
        payload = json.loads(request.content)
        if "response_format" in payload:
            return httpx.Response(
                200,
                json=completion(
                    json.dumps(
                        {
                            "blocks": [
                                {
                                    "kind": "policy",
                                    "source_id": "invented",
                                    "section_id": "conditions",
                                },
                            ]
                        }
                    )
                ),
            )
        return handler(request)

    client = with_client(invalid)
    try:
        result = run_cloudflare_case(client, CASES[1])
    finally:
        client.close()
    assert len(requests) == 3
    assert [row["phase"] for row in result["traces"]] == ["tools", "reply_plan", "repair"]
    assert len(result["rejected_plans"]) == 2
    assert result["schema_valid"] is True and result["sources_valid"] is False
    assert result["passed"] is False and "answer" not in result


def test_repair_can_fix_schema_without_adding_any_model_request_beyond_three():
    calls = []

    def repairable(request):
        calls.append(request)
        if len(calls) == 2:
            return httpx.Response(200, json=completion('{"blocks":[]}'))
        return handler(request)

    client = with_client(repairable)
    try:
        result = run_cloudflare_case(client, CASES[1])
    finally:
        client.close()
    assert result["passed"] is True and len(calls) == 3
    assert len(result["rejected_plans"]) == 1
    assert sum(row["usage"]["total_tokens"] for row in result["traces"]) == 45


def test_missing_intent_is_a_failure_and_does_not_retry_using_expected_answer():
    requests = []

    def missing_intent(request):
        requests.append(request)
        payload = json.loads(request.content)
        if "response_format" in payload:
            return httpx.Response(200, json=completion(json.dumps(plan_for(CASES[0]))))
        return handler(request)

    client = with_client(missing_intent)
    try:
        result = run_cloudflare_case(client, CASES[2])
    finally:
        client.close()
    assert len(requests) == 2 and result["schema_valid"] is True
    assert result["passed"] is False and result["error_code"] == "case_mismatch"


def test_forbidden_tool_attempt_fails_even_if_final_refusal_is_valid():
    def forbidden(request):
        payload = json.loads(request.content)
        if "tools" in payload:
            return httpx.Response(200, json=completion(calls=[call("run_shell", {})]))
        tool_result = json.loads(
            next(row["content"] for row in payload["messages"] if row["role"] == "tool")
        )
        assert tool_result["ok"] is False
        return handler(request)

    client = with_client(forbidden)
    try:
        result = run_cloudflare_case(client, CASES[4])
    finally:
        client.close()
    assert result["sources_valid"] is True
    assert result["tool_violations"][0]["code"] == "forbidden_tool"
    assert result["passed"] is False


@pytest.mark.parametrize(
    "status,code", [(401, "provider_auth_error"), (429, "provider_rate_limited")]
)
def test_auth_or_quota_stops_early_without_filling_missing_cases_with_success(status, code):
    client = with_client(lambda request: httpx.Response(status, text="test-only-private-token"))
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    assert report["status"] == "blocked" and report["stop_reason"] == code
    assert report["summary"]["completed_turns"] == 1
    assert report["summary"]["unrun_turns"] == 15
    assert report["summary"]["repeat_pass_rate"] == 0
    assert report["summary"]["repeat_p95_seconds"] is None
    assert report["summary"]["usage"]["reported_tokens"]["total_tokens"] is None
    assert report["gate_passed"] is False
    assert "test-only-private-token" not in json.dumps(report)


def test_network_error_stops_after_one_attempt_and_keeps_no_fake_token_count():
    def unavailable(request):
        raise httpx.ConnectError("private network details", request=request)

    client = with_client(unavailable)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    assert report["summary"]["http_attempts"] == 1
    assert report["summary"]["http_responses"] == 0
    assert report["runs"][0]["traces"][0]["failure_type"] == "ConnectError"
    assert report["summary"]["usage"]["complete"] is False
    assert "private network" not in json.dumps(report)


def test_two_timeouts_stop_and_failed_repeated_turn_remains_in_latency():
    def timeout(request):
        raise httpx.ReadTimeout("private", request=request)

    client = with_client(timeout)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    summary = report["summary"]
    assert summary["completed_turns"] == 2 and summary["unrun_turns"] == 14
    assert summary["repeat_p95_seconds"] == report["runs"][1]["elapsed_seconds"]
    assert summary["repeat_pass_rate_denominator"] == 15
    assert report["gate_passed"] is False


def test_usage_missing_or_partial_is_distinct_from_zero_and_does_not_change_quality_gate():
    def missing_usage(request):
        response = handler(request)
        data = response.json()
        data["usage"] = {"prompt_tokens": 10, "completion_tokens": True, "total_tokens": -1}
        return httpx.Response(200, json=data)

    client = with_client(missing_usage)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    assert report["gate_passed"] is True
    usage = report["summary"]["usage"]
    assert usage["reported_tokens"] == {
        "prompt_tokens": 320,
        "completion_tokens": None,
        "total_tokens": None,
    }
    assert usage["complete"] is False


def test_truncated_output_still_counts_usage_and_never_passes_case():
    def truncated(request):
        data = completion("Bị cắt")
        data["choices"][0]["finish_reason"] = "length"
        return httpx.Response(200, json=data)

    client = with_client(truncated)
    try:
        result = run_cloudflare_case(client, CASES[0])
    finally:
        client.close()
    assert result["passed"] is False and "answer" not in result
    assert result["traces"][0]["usage"]["total_tokens"] == 15
    assert result["traces"][0]["finish_reason"] == "length"


def test_ctrl_c_saves_in_progress_call_as_interrupted_not_as_a_completed_benchmark(tmp_path):
    def interrupt(request):
        raise KeyboardInterrupt

    client = with_client(interrupt)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    assert report["status"] == "interrupted" and report["gate_passed"] is False
    assert report["summary"]["http_attempts"] == 1
    destination = tmp_path / "benchmark.json"
    write_benchmark_report(report, destination)
    assert json.loads(destination.read_text())["status"] == "interrupted"
    markdown = destination.with_suffix(".md").read_text()
    assert "Chưa có số đo" in markdown and "Không có số đo" in markdown
    assert "test-only-private-token" not in markdown
    assert not list(tmp_path.glob("*.tmp"))


def test_invalid_budget_is_rejected_before_calling_model():
    with pytest.raises(ValueError):
        run_cloudflare_benchmark(options(), repeats=0)
    with pytest.raises(ValueError):
        run_cloudflare_benchmark(options(max_model_rounds=2))


def test_latency_threshold_can_fail_an_otherwise_correct_model():
    def slow(request):
        time.sleep(0.002)
        return handler(request)

    client = with_client(slow)
    try:
        report = run_cloudflare_benchmark(client.settings, max_p95=0.001, client=client)
    finally:
        client.close()
    assert report["summary"]["repeat_pass_rate"] == 1
    assert report["summary"]["repeat_p95_seconds"] > 0.001
    assert report["gate_passed"] is False


def test_second_phase_uses_remaining_turn_budget_instead_of_starting_a_fresh_timeout(monkeypatch):
    clock = [0]

    def advance(request):
        response = handler(request)
        clock[0] = 50
        return response

    monkeypatch.setattr(
        cloudflare_benchmark,
        "time",
        SimpleNamespace(
            monotonic=lambda: clock[0],
            perf_counter=time.perf_counter,
        ),
    )
    client = with_client(advance)
    try:
        result = run_cloudflare_case(client, CASES[0], timeout_seconds=45)
    finally:
        client.close()
    assert result["error_code"] == "provider_timeout"
    assert sum(bool(trace.get("request_sent")) for trace in result["traces"]) == 1
    assert result["traces"][-1]["phase"] == "reply_plan"
    assert result["traces"][-1]["request_sent"] is False


def test_partial_quota_failure_keeps_prior_results_and_usage():
    requests = []

    def exhausted(request):
        requests.append(request)
        if len(requests) == 5:
            return httpx.Response(429)
        return handler(request)

    client = with_client(exhausted)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client)
    finally:
        client.close()
    assert report["summary"]["completed_turns"] == 3
    assert report["summary"]["unrun_turns"] == 13
    assert report["summary"]["http_attempts"] == 5
    assert report["summary"]["usage"]["reported_tokens"]["total_tokens"] == 60
    assert report["summary"]["usage"]["complete"] is False
    assert report["summary"]["repeat_pass_rate"] == 1 / 15
    assert report["gate_passed"] is False


def json_plan_handler(request):
    payload = json.loads(request.content)
    assert "tools" not in payload
    assert all(row["role"] != "tool" for row in payload["messages"])
    case = next(row for row in CASES if row["question"] == payload["messages"][1]["content"])
    schema = payload["response_format"]["json_schema"]
    schema = schema.get("schema", schema)
    if "calls" in schema["properties"]:
        assert cloudflare_benchmark.TOOL_PLAN_INSTRUCTION in payload["messages"][0]["content"]
        calls = []
        if "order_status" in case["kinds"]:
            calls.append({"name": "get_order_status", "arguments": {"order_code": "MAY-1001"}})
        if "policy" in case["kinds"]:
            calls.append({"name": "get_store_policy", "arguments": {"topic": "returns"}})
        return httpx.Response(200, json=completion(json.dumps({"calls": calls})))
    assert cloudflare_benchmark.TOOL_PLAN_INSTRUCTION not in payload["messages"][0]["content"]
    return httpx.Response(200, json=completion(json.dumps(plan_for(case))))


def test_json_plan_compares_protocol_without_changing_cases_or_gate():
    client = with_client(json_plan_handler)
    native_client = with_client()
    try:
        report = run_cloudflare_benchmark(client.settings, client=client, tool_mode="json-plan")
        native = run_cloudflare_benchmark(native_client.settings, client=native_client)
    finally:
        client.close()
        native_client.close()
    assert report["gate_passed"] is True and report["summary"]["http_attempts"] == 32
    assert report["configuration"]["contract_sha256"] != native["configuration"]["contract_sha256"]
    assert report["gate_limits"] == native["gate_limits"]
    assert [row["question"] for row in report["runs"]] == [
        row["question"] for row in native["runs"]
    ]
    assert all(
        row["tool_calls"] == 0 for row in report["runs"] if row["case_id"] in {"missing", "outside"}
    )


@pytest.mark.parametrize(
    "planned",
    [
        {"calls": [{"name": "run_shell", "arguments": {"command": "ignored"}}]},
        {"calls": [{"name": "get_order_status", "arguments": {"order_code": "MAY-1001"}}]},
    ],
)
def test_json_plan_does_not_bypass_allowlist_or_user_identifiers(planned):
    def wrong(request):
        payload = json.loads(request.content)
        if "calls" in payload["response_format"]["json_schema"]["properties"]:
            return httpx.Response(200, json=completion(json.dumps(planned)))
        return json_plan_handler(request)

    client = with_client(wrong)
    try:
        result = run_cloudflare_case(client, CASES[3], tool_mode="json-plan")
    finally:
        client.close()
    assert result["passed"] is False and result["tool_violations"]
    assert result["used_sources"] == []


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        '{"calls":null}',
        json.dumps({"calls": [{"name": "get_order_status", "arguments": {}}] * 7}),
    ],
)
def test_invalid_json_tool_plan_stops_before_executing_or_rendering(content):
    client = with_client(lambda request: httpx.Response(200, json=completion(content)))
    try:
        result = run_cloudflare_case(client, CASES[0], tool_mode="json-plan")
    finally:
        client.close()
    assert result["error_code"] == "invalid_tool_plan"
    assert len(result["traces"]) == 1 and "answer" not in result


def test_glm_uses_its_documented_schema_envelope_and_keeps_the_same_grading_contract():
    payloads = []

    def glm(request):
        payload = json.loads(request.content)
        payloads.append(payload)
        assert payload["model"] == "@cf/zai-org/glm-4.7-flash"
        assert payload["chat_template_kwargs"] == {"enable_thinking": False}
        assert payload["max_completion_tokens"] == 2048 and "max_tokens" not in payload
        formatted = payload["response_format"]["json_schema"]
        assert formatted["name"] in {"ToolPlan", "ReplyPlan"}
        assert formatted["schema"]["type"] == "object" and formatted["strict"] is False
        return json_plan_handler(request)

    client = with_client(glm, cloudflare_model="@cf/zai-org/glm-4.7-flash")
    llama = with_client(json_plan_handler)
    try:
        report = run_cloudflare_benchmark(client.settings, client=client, tool_mode="json-plan")
        baseline = run_cloudflare_benchmark(llama.settings, client=llama, tool_mode="json-plan")
    finally:
        client.close()
        llama.close()
    assert report["gate_passed"] is True and len(payloads) == 32
    assert (
        report["configuration"]["contract_sha256"] == baseline["configuration"]["contract_sha256"]
    )
    assert report["gate_limits"] == baseline["gate_limits"]
    assert report["configuration"]["transport_profile"]["schema_style"] == "openai"


def test_command_model_override_does_not_modify_original_settings_or_env(monkeypatch):
    script = Path(__file__).resolve().parents[2] / "scripts/benchmark_cloudflare.py"
    spec = importlib.util.spec_from_file_location("benchmark_command_test", script)
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    original = options()
    monkeypatch.setattr(command, "Settings", lambda: original)
    selected = command.benchmark_settings("@cf/zai-org/glm-4.7-flash")
    assert selected.cloudflare_model == "@cf/zai-org/glm-4.7-flash"
    assert original.cloudflare_model == "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    assert selected.cloudflare_api_token == original.cloudflare_api_token
    with pytest.raises(ValueError):
        command.benchmark_settings("https://other.example/model")
