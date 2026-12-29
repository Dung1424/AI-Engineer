"""Tầng 4: Grounding Verifier chống LLM bịa dòng lỗi, khử trùng lặp, chấm điểm PR & xuất Markdown."""

from __future__ import annotations

from code_reviewer.domain.models import (
    AstImpact,
    DiffFile,
    MergeDecision,
    ReviewFinding,
)

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SEVERITY_PENALTY = {"critical": 35, "high": 18, "medium": 8, "low": 3}


def _build_diff_line_index(files: list[DiffFile]) -> dict[str, dict[int, str]]:
    """Lập chỉ mục {file_path: {new_line_number: line_content}} từ diff thật."""
    index: dict[str, dict[int, str]] = {}
    for df in files:
        lines_map: dict[int, str] = {}
        for h in df.hunks:
            for dl in h.lines:
                if dl.new_line is not None:
                    lines_map[dl.new_line] = dl.content
        index[df.path] = lines_map
    return index


def verify_and_merge_findings(
    files: list[DiffFile],
    static_findings: list[ReviewFinding],
    llm_findings: list[ReviewFinding],
) -> tuple[list[ReviewFinding], int, int]:
    """
    Kiểm chứng từng finding từ LLM khớp với file & dòng thật trong diff:
    - Loại bỏ mọi finding trỏ tới file không tồn tại hoặc số dòng nằm ngoài diff (hallucination).
    - Kiểm tra bằng chứng code (`evidence`) có liên quan thực sự tới dòng/vùng lân cận.
    - Gộp trùng lặp theo `(file, line, category)` ưu tiên nguồn static xác định.
    """
    line_index = _build_diff_line_index(files)
    verified: list[ReviewFinding] = list(static_findings)
    dropped_hallucinations = 0

    for item in llm_findings:
        file_lines = line_index.get(item.file)
        if not file_lines:
            dropped_hallucinations += 1
            continue

        # Chấp nhận sai lệch tối đa ±2 dòng quanh hunk để tránh làm rớt lỗi thật do đếm dòng
        matched_line: int | None = None
        if item.line in file_lines:
            matched_line = item.line
        else:
            for delta in (-1, 1, -2, 2):
                if (item.line + delta) in file_lines:
                    matched_line = item.line + delta
                    break

        if matched_line is None:
            dropped_hallucinations += 1
            continue

        # Kiểm chứng evidence nếu LLM cung cấp chuỗi trích dẫn
        ev = item.evidence.strip()
        if ev:
            window_text = "\n".join(
                file_lines.get(matched_line + d, "") for d in (-2, -1, 0, 1, 2)
            )
            tokens = [tok for tok in ev.split() if len(tok) >= 3][:4]
            if tokens and not any(tok in window_text for tok in tokens):
                dropped_hallucinations += 1
                continue

        # Chuẩn hóa evidence về đúng 1 dòng gọn gàng từ dòng thực tế nếu AI trích nhiều dòng
        real_line = file_lines[matched_line].strip()[:140]
        clean_ev = real_line if (not ev or "\n" in ev) else ev[:140]
        verified.append(
            item.model_copy(
                update={
                    "line": matched_line,
                    "evidence": clean_ev,
                    "verified": True,
                }
            )
        )

    # Khử trùng lặp theo (file, line, category) — giữ bản có mức độ cao hơn / nguồn static trước
    dedup_map: dict[tuple[str, int, str], ReviewFinding] = {}
    dedup_count = 0
    for f in verified:
        key = (f.file, f.line, f.category)
        existing = dedup_map.get(key)
        if existing is None:
            dedup_map[key] = f
        else:
            dedup_count += 1
            if SEVERITY_RANK[f.severity] < SEVERITY_RANK[existing.severity]:
                dedup_map[key] = f

    merged = sorted(
        dedup_map.values(),
        key=lambda f: (SEVERITY_RANK[f.severity], f.file, f.line),
    )
    return merged, dropped_hallucinations, dedup_count


def score_and_decide(findings: list[ReviewFinding]) -> tuple[int, MergeDecision, str]:
    """Tính điểm sức khỏe PR (0–100) và cổng quyết định BLOCK / COMMENT / APPROVE."""
    penalty = sum(SEVERITY_PENALTY[f.severity] for f in findings)
    score = max(0, 100 - penalty)

    crit = sum(1 for f in findings if f.severity == "critical")
    high = sum(1 for f in findings if f.severity == "high")
    med = sum(1 for f in findings if f.severity == "medium")

    if crit > 0:
        decision: MergeDecision = "BLOCK"
        summary = (
            f"CHẶN MERGE: phát hiện {crit} lỗi nghiêm trọng (Critical) và {high} lỗi mức cao. "
            "Cần vá dứt điểm trước khi gộp vào nhánh chính."
        )
    elif high > 0 or med >= 3:
        decision = "COMMENT"
        summary = (
            f"CẦN XEM LẠI: có {high} cảnh báo mức cao và {med} góp ý trung bình. "
            "Nên bổ sung kiểm soát trước khi phát hành."
        )
    else:
        decision = "APPROVE"
        summary = (
            "ĐẠT CHUẨN: không phát hiện lỗ hổng bảo mật hay lỗi logic nghiêm trọng "
            "trong phạm vi thay đổi."
        )
    return score, decision, summary


def render_github_markdown(
    title: str,
    score: int,
    decision: MergeDecision,
    summary: str,
    findings: list[ReviewFinding],
    impacts: list[AstImpact],
    dropped_hallucinations: int,
) -> str:
    """Xuất báo cáo Markdown chuẩn để dán thẳng vào phần bình luận Pull Request trên GitHub."""
    badge = {"BLOCK": "🔴 BLOCK", "COMMENT": "🟡 COMMENT", "APPROVE": "🟢 APPROVE"}[decision]
    lines = [
        f"## Mây Guard AI Code Review — {title}",
        "",
        f"- **Quyết định:** {badge} · **Điểm PR:** `{score}/100`",
        f"- **Tóm tắt:** {summary}",
        f"- **Kiểm chứng Grounding:** Đã lọc bỏ `{dropped_hallucinations}` nhận xét không khớp số dòng/ngữ cảnh.",
        "",
    ]
    if impacts:
        lines.append("### Phạm vi ảnh hưởng AST (Blast Radius)")
        for imp in impacts:
            callers = ", ".join(f"`{c}`" for c in imp.callers) if imp.callers else "chưa ghi nhận caller ngoài file"
            lines.append(f"- `{imp.file}:{imp.line}` — `{imp.symbol}()` → gọi từ: {callers}")
        lines.append("")

    if not findings:
        lines.append("### Kết quả kiểm tra\nKhông có lỗi nào cần sửa. Có thể tiến hành merge.")
        return "\n".join(lines)

    lines.append(f"### Danh sách phát hiện ({len(findings)})")
    for idx, f in enumerate(findings, start=1):
        lines.append(
            f"\n#### {idx}. [{f.severity.upper()}] {f.title} (`{f.rule_id}` · {f.source})"
        )
        lines.append(f"- **Vị trí:** `{f.file}:{f.line}`")
        lines.append(f"- **Dẫn chứng:** `{f.evidence}`")
        lines.append(f"- **Giải thích:** {f.explanation}")
        if f.suggested_patch:
            lines.append(f"- **Đề xuất sửa:** {f.suggested_patch}")
    return "\n".join(lines)
