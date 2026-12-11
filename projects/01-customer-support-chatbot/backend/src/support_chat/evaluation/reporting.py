"""Lưu báo cáo benchmark và checkpoint nguyên tử, không ghi cấu hình bí mật."""

import json
from pathlib import Path


def render_benchmark_report(report):
    summary = report.get("summary", {})
    configuration = report["configuration"]
    labels = {
        "running": "Đang chạy",
        "completed": "Đã chạy đủ",
        "blocked": "Đang vướng",
        "interrupted": "Đã dừng",
    }
    lines = [
        "# Benchmark Cloudflare — M0",
        "",
        f"Thời điểm UTC: {report['created_at']}",
        "",
        f"Model: `{report['model']}`",
        "",
        f"Luồng xử lý: `{configuration.get('tool_mode', 'native')}`. Bộ ca: `{configuration.get('suite', 'baseline')}`.",
        "",
        f"Trạng thái: **{labels[report['status']]}**. Qua cổng khả thi: **{'Có' if report['gate_passed'] else 'Chưa'}**.",
        "",
        "Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.",
        "",
        f"Hợp đồng: `{configuration['harness_revision']}` / `{configuration['contract_sha256']}`.",
        "",
        "## Số đo",
        "",
        "| Chỉ số | Giá trị |",
        "| --- | --- |",
    ]
    fields = {
        "Lượt dự kiến": "planned_turns",
        "Lượt đã chạy": "completed_turns",
        "Lượt chưa chạy": "unrun_turns",
        "Thời gian lượt đầu (giây)": "first_turn_seconds",
        "p50 lượt lặp (giây)": "repeat_p50_seconds",
        "p95 lượt lặp (giây)": "repeat_p95_seconds",
        "Tỷ lệ đạt / toàn bộ lượt lặp dự kiến": "repeat_pass_rate",
        "Lần bắt đầu gọi HTTP": "http_attempts",
        "Phản hồi HTTP nhận được": "http_responses",
        "Lần sửa JSON": "repair_calls",
    }
    for label, key in fields.items():
        value = summary.get(key)
        lines.append(f"| {label} | {value if value is not None else 'Chưa có số đo'} |")
    usage = summary.get("usage", {})
    lines.extend(["", "## Token nhà cung cấp báo", "", "| Loại | Tổng đã báo |", "| --- | --- |"])
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = usage.get("reported_tokens", {}).get(key)
        lines.append(f"| {key} | {value if value is not None else 'Không có số đo'} |")
    lines.extend(
        [
            "",
            f"Đủ số đo token cho mọi lần gọi: **{'Có' if usage.get('complete') else 'Chưa'}**. Không quy đổi token thành chi phí hoặc Neurons.",
            "",
            "## Từng lượt",
            "",
            "| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in report["runs"]:
        lines.append(
            f"| {row['sample']} | {row['case_id']} | {row.get('repeat') or '—'} | "
            f"{'Có' if row['passed'] else 'Không'} | {row['elapsed_seconds']} | "
            f"{row.get('error_code', '—')} |"
        )
    if report.get("stop_reason"):
        lines.extend(
            ["", f"Dừng vì: `{report['stop_reason']}`. Các ca chưa chạy không được tính là đạt."]
        )
    limits = report["gate_limits"]
    lines.extend(
        [
            "",
            "## Điều kiện qua cổng",
            "",
            f"Chạy đủ lượt đầu và {configuration['fixture_cases']} ca × ít nhất {limits['min_repeats_per_case']} lần; lượt đầu đạt; "
            f"tỷ lệ đạt từ {limits['min_repeat_pass_rate']:.0%}; p95 toàn lượt lặp ≤ {limits['repeat_p95_seconds']} giây; "
            "mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.",
            "",
            "Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. "
            "Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.",
            "",
            "Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. "
            "Luồng intent dùng IntentPlan một lần, backend lấy mã và dựng nội dung; native/json-plan dùng hai pha. "
            "Kết quả chỉ thuộc mode/suite trong báo cáo, chưa tự nghiệm thu toàn bộ M0 hoặc áp dụng vào chatbot sản phẩm M4.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_benchmark_report(report, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    for path, content in (
        (destination, json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
        (destination.with_suffix(".md"), render_benchmark_report(report)),
    ):
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(content, encoding="utf8")
        temporary.replace(path)
