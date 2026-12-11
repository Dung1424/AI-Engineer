"""Đo cổng khả thi M0 trên Cloudflare thật bằng fixture; không đọc hoặc sửa database."""

import argparse
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from support_chat.config import Settings
from support_chat.evaluation.cloudflare_benchmark import run_cloudflare_benchmark
from support_chat.evaluation.fixtures import CASES
from support_chat.evaluation.intent_cases import VARIATION_CASES
from support_chat.evaluation.reporting import write_benchmark_report

ROOT = Path(__file__).resolve().parents[1]


def benchmark_settings(model=None):
    """Đổi model chỉ cho lần chạy này; không ghi đè backend/.env."""
    settings = Settings()
    if model is not None:
        if not re.fullmatch(r"@(cf|hf)/[A-Za-z0-9._/-]{1,150}", model):
            raise ValueError("Tên model phải có dạng @cf/nhà-cung-cấp/tên-model hoặc @hf/...")
        settings = settings.model_copy(update={"cloudflare_model": model})
    return settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", help="Model chỉ dùng cho benchmark này; giữ nguyên model trong .env và chatbot."
    )
    parser.add_argument(
        "--tool-mode",
        "--workflow",
        choices=["native", "json-plan", "intent"],
        default="native",
        help="Native/json-plan hai pha; intent chỉ phân tích ý định một lần rồi backend trả lời.",
    )
    parser.add_argument(
        "--suite",
        choices=["baseline", "variations"],
        default="baseline",
        help="Năm ca gốc hoặc mười ca phát triển bổ sung; báo cáo tách riêng.",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=3,
        choices=range(1, 6),
        help="Số lần lặp mỗi ca; 1 để smoke, ít nhất 3 để xét cổng M0.",
    )
    parser.add_argument(
        "--max-p95",
        type=float,
        default=15,
        help="Ngưỡng p95 toàn lượt, mặc định 15 giây.",
    )
    parser.add_argument(
        "--pause-seconds",
        type=float,
        default=0,
        help="Nghỉ giữa các ca, từ 0 đến 30 giây; không tính vào độ trễ ca.",
    )
    args = parser.parse_args()
    if not 0 < args.max_p95 <= 120 or not 0 <= args.pause_seconds <= 30:
        parser.error("Ngưỡng p95 phải trong (0, 120], thời gian nghỉ trong [0, 30].")
    try:
        settings = benchmark_settings(args.model)
    except (ValidationError, ValueError):
        parser.error(
            "Cấu hình hoặc tên model không hợp lệ; kiểm Account ID, model ID và các giới hạn."
        )
    if settings.max_model_rounds < (1 if args.tool_mode == "intent" else 3):
        parser.error("SUPPORT_MAX_MODEL_ROUNDS cần ít nhất 3 cho benchmark hai pha và sửa JSON.")
    case_count = len(CASES if args.suite == "baseline" else VARIATION_CASES)
    planned_turns = 1 + case_count * args.repeats
    max_calls = planned_turns * (1 if args.tool_mode == "intent" else 3)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    model_tag = hashlib.sha256(settings.cloudflare_model.encode()).hexdigest()[:10]
    destination = (
        ROOT
        / "backend/runtime"
        / f"m0-cloudflare-{args.tool_mode}-{args.suite}-{model_tag}-{stamp}.json"
    )
    latest = ROOT / "backend/runtime/m0-cloudflare-latest.json"
    mode_latest = ROOT / "backend/runtime" / f"m0-cloudflare-{args.tool_mode}-latest.json"
    model_latest = (
        ROOT / "backend/runtime" / f"m0-cloudflare-{args.tool_mode}-{model_tag}-latest.json"
    )
    suite_latest = (
        ROOT
        / "backend/runtime"
        / f"m0-cloudflare-{args.tool_mode}-{args.suite}-{model_tag}-latest.json"
    )
    report_paths = (destination, latest, mode_latest, model_latest, suite_latest)
    print(f"Model: {settings.cloudflare_model}", flush=True)
    print(f"Luồng xử lý: {args.tool_mode} · Bộ ca: {args.suite}", flush=True)
    print(
        f"Dự kiến {planned_turns} lượt, tối đa {max_calls} lần gọi model; sử dụng quota Workers AI.",
        flush=True,
    )

    def checkpoint(report):
        for path in report_paths:
            write_benchmark_report(report, path)
        row = report["runs"][-1]
        print(
            f"{len(report['runs'])}/{planned_turns} · {row['sample']} · {row['case_id']} · "
            f"{'đạt' if row['passed'] else 'chưa đạt'} · {row['elapsed_seconds']} giây"
            + (f" · {row['error_code']}" if row.get("error_code") else ""),
            flush=True,
        )

    report = run_cloudflare_benchmark(
        settings,
        repeats=args.repeats,
        max_p95=args.max_p95,
        pause_seconds=args.pause_seconds,
        on_result=checkpoint,
        tool_mode=args.tool_mode,
        suite=args.suite,
    )
    for path in report_paths:
        write_benchmark_report(report, path)
    print("Báo cáo:", destination.with_suffix(".md").relative_to(ROOT))
    print("Bản mới nhất:", latest.with_suffix(".md").relative_to(ROOT))
    print("Qua cổng khả thi:", "Có" if report["gate_passed"] else "Chưa")
    summary = report["summary"]
    print(
        "p50 / p95 lượt lặp:",
        summary["repeat_p50_seconds"]
        if summary["repeat_p50_seconds"] is not None
        else "chưa có số đo",
        "/",
        summary["repeat_p95_seconds"]
        if summary["repeat_p95_seconds"] is not None
        else "chưa có số đo",
    )
    print("Tỷ lệ đạt:", f"{summary['repeat_pass_rate']:.1%}")
    if report.get("stop_reason"):
        print("Dừng vì:", report["stop_reason"])
    return 130 if report["status"] == "interrupted" else 0 if report["gate_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
