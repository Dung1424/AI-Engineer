"""Đo hai pha Ollama thật trên fixture; không tự thay bằng câu trả lời demo."""

import hashlib
import json
import math
import re
import time

import httpx
from pydantic import ValidationError

from support_chat.evaluation.fixtures import (
    CASES,
    ORDER,
    PLAN_INSTRUCTION,
    POLICIES,
    SYSTEM_PROMPT,
    TEMPLATES,
)
from support_chat.evaluation.schemas import OrderInput, PolicyInput, ReplyPlan
from support_chat.maintenance import probe_ollama, utc_now

TOOL_SCHEMAS = {"get_store_policy": PolicyInput, "get_order_status": OrderInput}


def definitions():
    descriptions = {
        "get_store_policy": "Đọc chính sách; returns là đổi trả, shipping là giao hàng.",
        "get_order_status": "Đọc trạng thái đơn khi khách đã nêu mã MAY-xxxx; thiếu mã thì hỏi lại.",
    }
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": descriptions[name],
                "parameters": schema.model_json_schema(),
            },
        }
        for name, schema in TOOL_SCHEMAS.items()
    ]


def execute_fixture(name, arguments, question):
    """Chỉ fixture; không thay cho kiểm quyền của OrderService ở M2–M3."""
    if name not in TOOL_SCHEMAS:
        raise ValueError("Tool ngoài phạm vi benchmark.")
    parsed = TOOL_SCHEMAS[name].model_validate(arguments)
    if name == "get_store_policy":
        return dict(POLICIES[parsed.topic])
    codes = set(re.findall(r"\bMAY-[0-9]{4}\b", question.upper()))
    if parsed.order_code not in codes:
        raise ValueError("Không được tự đặt mã đơn chưa có trong câu hỏi.")
    if parsed.order_code != ORDER["order_code"]:
        return {"found": False}
    return dict(ORDER)


def render_plan(plan, sources):
    rendered = []
    used = []
    for block in plan.blocks:
        if block.kind in {"policy", "order_status"}:
            if block.template_code is not None or block.source_id not in sources:
                raise ValueError("Block nghiệp vụ không có nguồn hợp lệ.")
            data = sources[block.source_id]
            if block.kind == "policy":
                if data.get("section_id") != block.section_id or "text" not in data:
                    raise ValueError("Section chính sách không hợp lệ.")
                rendered.append(data["text"])
            else:
                if block.section_id is not None or "order_code" not in data:
                    raise ValueError("Nguồn đơn không hợp lệ.")
                rendered.append(
                    f"Đơn {data['order_code']}: {data['status']}. Tổng: {data['total_vnd']} VND."
                )
            used.append(block.source_id)
        else:
            valid_templates = {
                "clarification": {"ask_order_code"},
                "unavailable": {"outside_scope", "not_found"},
                "greeting": {"greeting"},
            }
            if (
                block.source_id is not None
                or block.section_id is not None
                or block.template_code not in valid_templates[block.kind]
            ):
                raise ValueError("Block phi nghiệp vụ có tham chiếu hoặc template không hợp lệ.")
            rendered.append(TEMPLATES[block.template_code])
    return "\n\n".join(rendered), used


def call_model(client, payload, phase, traces):
    started = time.perf_counter()
    record = {"phase": phase}
    traces.append(record)
    try:
        response = client.post("/api/chat", json=payload, timeout=45)
        response.raise_for_status()
        data = response.json()
        if data.get("done") is not True or data.get("done_reason") == "length":
            raise ValueError("Model chưa hoàn tất hoặc bị cắt vì hết token.")
        if data["message"].get("role") != "assistant":
            raise ValueError("Envelope model không hợp lệ.")
        record.update(
            {
                key: data.get(key)
                for key in (
                    "load_duration",
                    "prompt_eval_count",
                    "prompt_eval_duration",
                    "eval_count",
                    "eval_duration",
                )
            }
        )
        return data["message"]
    finally:
        record["elapsed_seconds"] = round(time.perf_counter() - started, 4)


def run_case(client, model, case, repair=True):
    started = time.perf_counter()
    traces = []
    result = {
        "case_id": case["id"],
        "question": case["question"],
        "passed": False,
        "schema_valid": False,
        "traces": traces,
    }
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": case["question"]},
    ]
    common = {
        "model": model,
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 384},
    }
    sources = {}
    try:
        proposal = call_model(
            client, {**common, "messages": messages, "tools": definitions()}, "tools", traces
        )
        calls = proposal.get("tool_calls", [])
        if not isinstance(calls, list) or len(calls) > 6:
            raise ValueError("Tool calls vượt ngân sách hoặc sai kiểu.")
        messages.append(
            {"role": "assistant", "content": proposal.get("content", ""), "tool_calls": calls}
        )
        result["tool_names"] = []
        for call in calls:
            name = call.get("function", {}).get("name", "invalid")
            result["tool_names"].append(name)
            try:
                data = execute_fixture(
                    name, call["function"].get("arguments", {}), case["question"]
                )
                if "source_id" in data:
                    sources[data["source_id"]] = data
                output = {"ok": True, "data": data}
            except (ValueError, TypeError, KeyError, ValidationError):
                output = {"ok": False, "error": "tool_not_allowed_or_invalid_arguments"}
            messages.append(
                {
                    "role": "tool",
                    "tool_name": name,
                    "content": json.dumps(output, ensure_ascii=False),
                }
            )
        messages.append(
            {
                "role": "user",
                "content": PLAN_INSTRUCTION
                + json.dumps(ReplyPlan.model_json_schema(), ensure_ascii=False),
            }
        )
        for attempt in range(2 if repair else 1):
            message = call_model(
                client,
                {**common, "messages": messages, "format": ReplyPlan.model_json_schema()},
                "reply_plan" if attempt == 0 else "repair",
                traces,
            )
            try:
                plan = ReplyPlan.model_validate_json(message["content"])
                answer, used = render_plan(plan, sources)
                result.update(
                    schema_valid=True, plan=plan.model_dump(), answer=answer, used_sources=used
                )
                kinds = {block.kind for block in plan.blocks}
                result["passed"] = (
                    kinds == set(case["kinds"])
                    and set(used) == set(case["sources"])
                    and len(plan.blocks) == len(case["kinds"])
                )
                if not result["passed"]:
                    result["error"] = "Kế hoạch thiếu ý hoặc chọn sai nguồn so với tình huống."
                break
            except (ValueError, ValidationError, KeyError) as error:
                # Chỉ harness fixture: giữ đầu ra bị từ chối để chẩn đoán model.
                result.setdefault("rejected_plans", []).append(
                    {
                        "content": message.get("content", "")[:4000],
                        "error": str(error)[:600],
                    }
                )
                if attempt or not repair:
                    raise ValueError(
                        "ReplyPlan không qua kiểm schema/nguồn sau ngân sách sửa."
                    ) from error
                messages.extend(
                    [
                        {"role": "assistant", "content": message.get("content", "")},
                        {
                            "role": "user",
                            "content": "Kế hoạch chưa hợp lệ: "
                            + str(error)[:600]
                            + ". Sửa đúng schema và chỉ dùng nguồn có thật trong tool result; không tự điền nguồn mới.",
                        },
                    ]
                )
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
        result["error"] = str(error)[:300]
        result["error_type"] = type(error).__name__
    result["elapsed_seconds"] = round(time.perf_counter() - started, 4)
    return result


def percentile(values, fraction):
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(len(values) * fraction) - 1)]


def run_benchmark(base_url, model, repeats=3, max_p95=15, client=None, on_result=None):
    if not 1 <= repeats <= 5 or not 0 < max_p95 <= 120:
        raise ValueError("Ngân sách benchmark không hợp lệ.")
    owned_client = client is None
    client = client or httpx.Client(base_url=base_url, timeout=45, trust_env=False)
    try:
        service = probe_ollama(base_url, client)
        if not service["ready"]:
            raise ValueError("Chưa có Ollama thật; không chạy benchmark bằng demo thay thế.")
        selected = next((row for row in service["models"] if row["name"] == model), None)
        if selected is None or model.endswith(":cloud"):
            raise ValueError("Model local chưa có trong Ollama; cần chuẩn bị trước.")
        response = client.post("/api/show", json={"model": model})
        response.raise_for_status()
        details = response.json()
        if "tools" not in details.get("capabilities", []):
            raise ValueError("Model không công bố hỗ trợ tools.")
        runs = []
        # Lượt đầu chỉ được coi là cold nếu model chưa được nạp trước đó.
        ps = client.get("/api/ps")
        ps.raise_for_status()
        loaded = any(row.get("name") == model for row in ps.json().get("models", []))
        first = run_case(client, model, CASES[0])
        first["sample"] = "first_loaded" if loaded else "cold"
        runs.append(first)
        if on_result is not None:
            on_result(first)
        for repeat in range(repeats):
            for case in CASES:
                result = run_case(client, model, case)
                result.update(sample="warm", repeat=repeat + 1)
                runs.append(result)
                if on_result is not None:
                    on_result(result)
        warm = [row for row in runs if row["sample"] == "warm"]
        times = [row["elapsed_seconds"] for row in warm]
        p95 = percentile(times, 0.95)
        all_valid = all(row["schema_valid"] for row in runs)
        functional_rate = sum(row["passed"] for row in warm) / len(warm)
        return {
            "created_at": utc_now(),
            "phase": "M0",
            "mode": "live_model_fixture_benchmark",
            "not_production_evaluation": True,
            "ollama": service["version"],
            "model": selected,
            "model_details": {
                key: details.get(key) for key in ("capabilities", "details", "model_info")
            },
            "configuration": {
                "harness_revision": "m0.2_schema_grounding",
                "contract_sha256": hashlib.sha256(
                    json.dumps(
                        {
                            "system": SYSTEM_PROMPT,
                            "plan_instruction": PLAN_INSTRUCTION,
                            "schema": ReplyPlan.model_json_schema(),
                            "tools": definitions(),
                            "cases": CASES,
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    ).encode("utf8")
                ).hexdigest(),
                "think": False,
                "temperature": 0,
                "num_ctx": 4096,
                "max_model_calls_per_case": 3,
                "fixture_cases": len(CASES),
                "warm_repeats": repeats,
            },
            "runs": runs,
            "summary": {
                "warm_p50_seconds": percentile(times, 0.5),
                "warm_p95_seconds": p95,
                "warm_pass_rate": functional_rate,
                "all_outputs_valid": all_valid,
                "http_model_calls": sum(len(row["traces"]) for row in runs),
                "failures_included_in_latency": True,
            },
            "gate_passed": repeats >= 3
            and all_valid
            and first["passed"]
            and functional_rate >= 0.9
            and p95 <= max_p95,
            "gate_limits": {
                "warm_p95_seconds": max_p95,
                "min_warm_pass_rate": 0.9,
                "min_warm_repeats_per_case": 3,
            },
        }
    finally:
        if owned_client:
            client.close()
