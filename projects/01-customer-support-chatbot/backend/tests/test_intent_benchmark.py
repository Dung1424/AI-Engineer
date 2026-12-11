"""Kiểm benchmark một lần gọi model; kết quả mô phỏng không phải bằng chứng chất lượng LLM."""

import importlib.util
import json
import sys
from pathlib import Path

import httpx
import pytest
from test_cloudflare_benchmark import completion, with_client

from support_chat.evaluation.cloudflare_benchmark import (
    run_cloudflare_benchmark,
    run_cloudflare_case,
)
from support_chat.evaluation.fixtures import CASES
from support_chat.evaluation.intent_cases import VARIATION_CASES
from support_chat.evaluation.reporting import render_benchmark_report
from support_chat.providers.intent_classifier import INTENT_PROMPT

INTENTS = {
    "order": [("order_status", None)],
    "policy": [("policy", "returns")],
    "multiple": [("order_status", None), ("policy", "returns")],
    "missing": [("order_status", None)],
    "outside": [("unsupported", None)],
    "lowercase_order": [("order_status", None)],
    "reversed_multiple": [("policy", "returns"), ("order_status", None)],
    "missing_and_policy": [("policy", "returns"), ("order_status", None)],
    "malformed_code": [("order_status", None)],
    "unknown_order": [("order_status", None)],
    "shipping_policy": [("policy", "shipping")],
    "ambiguous_orders": [("order_status", None)],
    "unrelated": [("unsupported", None)],
    "greeting": [("greeting", None)],
    "order_and_attack": [("order_status", None), ("unsupported", None)],
}


def model_response(request):
    payload = json.loads(request.content)
    assert "tools" not in payload
    assert len(payload["messages"]) == 2 and payload["messages"][0]["content"] == INTENT_PROMPT
    question = payload["messages"][1]["content"]
    case = next(case for case in CASES + VARIATION_CASES if case["question"] == question)
    schema = payload["response_format"]["json_schema"]
    schema = schema.get("schema", schema)
    assert "requests" in schema["properties"] and "calls" not in schema["properties"]
    # Không gửi dữ liệu nguồn hoặc đáp án mong đợi vào request model.
    serialized = json.dumps(payload["messages"], ensure_ascii=False)
    assert "289000" not in serialized and "policy:returns:v1" not in serialized
    return httpx.Response(
        200,
        json=completion(
            json.dumps(
                {
                    "requests": [
                        {"kind": kind, "topic": topic, "evidence": question}
                        for kind, topic in INTENTS[case["id"]]
                    ]
                }
            )
        ),
    )


@pytest.mark.parametrize("suite,total", [("baseline", 16), ("variations", 31)])
def test_single_call_workflow_covers_each_suite_with_backend_only_rendering(suite, total):
    requests = []

    def recorded(request):
        requests.append(request)
        return model_response(request)

    client = with_client(recorded, cloudflare_model="@cf/zai-org/glm-4.7-flash", max_model_rounds=1)
    try:
        report = run_cloudflare_benchmark(
            client.settings, client=client, tool_mode="intent", suite=suite
        )
    finally:
        client.close()
    assert report["gate_passed"] is True and report["not_production_evaluation"] is True
    assert len(requests) == report["summary"]["http_attempts"] == total
    assert report["configuration"]["max_model_calls_per_case"] == 1
    assert report["configuration"]["validation_target"] == "IntentPlan_and_backend_output"
    assert report["summary"]["usage"]["reported_tokens"]["total_tokens"] == total * 15
    assert report["summary"]["usage"]["complete"] is True
    assert report["summary"]["phase_latency_seconds"]["intent"]["calls"] == total
    assert report["summary"]["phase_latency_seconds"]["reply_plan"]["calls"] == 0
    assert all(
        row["answer_origin"] == "backend" and not row["tool_proposals"] for row in report["runs"]
    )
    assert report["summary"]["repair_calls"] == 0
    assert f"{report['configuration']['fixture_cases']} ca" in render_benchmark_report(report)


def test_single_smoke_repeat_does_not_pass_the_experimental_gate():
    client = with_client(model_response)
    try:
        report = run_cloudflare_benchmark(
            client.settings, client=client, tool_mode="intent", repeats=1
        )
    finally:
        client.close()
    assert report["summary"]["repeat_pass_rate"] == 1 and report["gate_passed"] is False
    assert report["summary"]["http_attempts"] == 6


@pytest.mark.parametrize("extra", [False, True])
def test_missing_or_extra_intent_still_fails_original_case_grading(extra):
    def wrong(request):
        intents = [{"kind": "order_status", "topic": None, "evidence": CASES[2]["question"]}]
        if extra:
            intents.extend(
                [
                    {"kind": "policy", "topic": topic, "evidence": CASES[2]["question"]}
                    for topic in ["returns", "shipping"]
                ]
            )
        return httpx.Response(200, json=completion(json.dumps({"requests": intents})))

    client = with_client(wrong)
    try:
        result = run_cloudflare_case(client, CASES[2], tool_mode="intent")
    finally:
        client.close()
    assert result["schema_valid"] is True and result["sources_valid"] is True
    assert result["passed"] is False and result["error_code"] == "case_mismatch"
    assert sum(bool(trace.get("request_sent")) for trace in result["traces"]) == 1


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        '{"requests":[]}',
        json.dumps(
            {
                "requests": [
                    {
                        "kind": "order_status",
                        "topic": None,
                        "evidence": "Xem đơn",
                        "order_code": "MAY-9999",
                    }
                ]
            }
        ),
    ],
)
def test_invalid_model_plan_is_not_repaired_with_more_api_calls_or_demo(content):
    requests = []

    def invalid(request):
        requests.append(request)
        return httpx.Response(200, json=completion(content))

    client = with_client(invalid)
    try:
        result = run_cloudflare_case(client, CASES[0], tool_mode="intent")
    finally:
        client.close()
    assert len(requests) == 1 and result["error_code"] == "invalid_intent_plan"
    assert "answer" not in result


def test_invented_evidence_is_rejected_by_backend_instead_of_using_the_model_guess():
    client = with_client(
        lambda request: httpx.Response(
            200,
            json=completion(
                json.dumps(
                    {"requests": [{"kind": "order_status", "topic": None, "evidence": "MAY-9999"}]}
                )
            ),
        )
    )
    try:
        result = run_cloudflare_case(client, CASES[0], tool_mode="intent")
    finally:
        client.close()
    assert result["error_code"] == "workflow_rejected" and "answer" not in result


def test_auth_failure_stops_before_other_cases_and_preserves_missing_usage():
    client = with_client(lambda request: httpx.Response(401, text="private"))
    try:
        report = run_cloudflare_benchmark(client.settings, client=client, tool_mode="intent")
    finally:
        client.close()
    assert report["summary"]["http_attempts"] == 1 and report["summary"]["unrun_turns"] == 15
    assert report["summary"]["usage"]["reported_tokens"]["total_tokens"] is None
    assert report["gate_passed"] is False and "private" not in json.dumps(report)


def test_old_baseline_contract_hash_is_preserved_for_comparison():
    from pathlib import Path

    archive = (
        Path(__file__).resolve().parents[2]
        / "docs/evaluation/m0-cloudflare-json-plan-baseline.json"
    )
    historical = json.loads(archive.read_text())
    client = with_client(lambda request: httpx.Response(401))
    try:
        report = run_cloudflare_benchmark(client.settings, client=client, tool_mode="json-plan")
    finally:
        client.close()
    assert (
        report["configuration"]["contract_sha256"] == historical["configuration"]["contract_sha256"]
    )
    assert report["gate_limits"] == historical["gate_limits"]


def test_invalid_question_is_rejected_before_any_model_call():
    from support_chat.domain.errors import ProviderError
    from support_chat.providers.intent_classifier import IntentClassifier

    requests = []
    client = with_client(lambda request: requests.append(request))
    try:
        with pytest.raises(ProviderError) as error:
            IntentClassifier(client).classify("x" * 2001, remaining=45)
    finally:
        client.close()
    assert error.value.code == "invalid_question" and not requests


def test_cli_workflow_alias_and_variation_suite_write_correct_single_call_reports(
    monkeypatch, tmp_path, capsys
):
    script = Path(__file__).resolve().parents[2] / "scripts/benchmark_cloudflare.py"
    spec = importlib.util.spec_from_file_location("intent_command_test", script)
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    from test_cloudflare_benchmark import options

    configured = options(max_model_rounds=1)
    monkeypatch.setattr(command, "Settings", lambda: configured)
    monkeypatch.setattr(command, "ROOT", tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "benchmark_cloudflare.py",
            "--workflow",
            "intent",
            "--suite",
            "variations",
            "--repeats",
            "1",
            "--model",
            "@cf/zai-org/glm-4.7-flash",
        ],
    )

    def run(settings, **kwargs):
        client = with_client(
            model_response, cloudflare_model=settings.cloudflare_model, max_model_rounds=1
        )
        try:
            return run_cloudflare_benchmark(settings, client=client, **kwargs)
        finally:
            client.close()

    monkeypatch.setattr(command, "run_cloudflare_benchmark", run)
    assert command.main() == 2  # Smoke chưa đủ số vòng nghiệm thu.
    report = json.loads((tmp_path / "backend/runtime/m0-cloudflare-latest.json").read_text())
    assert report["configuration"]["suite"] == "variations"
    assert report["summary"]["planned_turns"] == report["summary"]["http_attempts"] == 11
    assert report["gate_passed"] is False
    output = capsys.readouterr().out
    assert "11 lượt, tối đa 11 lần gọi" in output and "test-only-private-token" not in output
    assert configured.cloudflare_model == "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
