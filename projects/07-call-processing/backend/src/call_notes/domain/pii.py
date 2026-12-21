"""Che thông tin nhạy cảm (PII: SĐT VN, Email, CCCD/Thẻ) và xuất báo cáo Markdown / CSV."""

import csv
import io
import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
VN_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,9}(?!\d)")
ID_CARD_RE = re.compile(r"(?<!\d)\d{12,16}(?!\d)")


def redact_pii(text: str) -> str:
    if not text:
        return text
    masked = EMAIL_RE.sub("[EMAIL ĐÃ CHE]", text)
    masked = ID_CARD_RE.sub("[SỐ ĐỊNH DANH ĐÃ CHE]", masked)
    masked = VN_PHONE_RE.sub("[SĐT ĐÃ CHE]", masked)
    return masked


def redact_snapshot(snapshot: dict) -> dict:
    """Trả bản sao snapshot đã che toàn bộ PII trong transcript và report."""
    import copy

    out = copy.deepcopy(snapshot)
    if out.get("transcript"):
        for seg in out["transcript"].get("segments", []):
            seg["text"] = redact_pii(seg.get("text", ""))
    if out.get("report") and out["report"].get("content"):
        content = out["report"]["content"]
        if content.get("summary"):
            content["summary"] = redact_pii(content["summary"])
        for bucket in ("key_points", "decisions", "actions"):
            for pt in content.get(bucket, []):
                pt["text"] = redact_pii(pt.get("text", ""))
                for cit in pt.get("citations", []):
                    cit["quote"] = redact_pii(cit.get("quote", ""))
        qa = content.get("agent_scorecard")
        if qa:
            qa["strengths"] = [redact_pii(s) for s in qa.get("strengths", [])]
            qa["coaching_tips"] = [redact_pii(s) for s in qa.get("coaching_tips", [])]
            for c in qa.get("criteria", []):
                c["reason"] = redact_pii(c.get("reason", ""))
                for cit in c.get("citations", []):
                    cit["quote"] = redact_pii(cit.get("quote", ""))
            for v in qa.get("fatal_violations", []):
                v["reason"] = redact_pii(v.get("reason", ""))
                for cit in v.get("citations", []):
                    cit["quote"] = redact_pii(cit.get("quote", ""))
        sent = content.get("customer_sentiment")
        if sent:
            sent["summary"] = redact_pii(sent.get("summary", ""))
            for sig in sent.get("signals", []):
                sig["quote"] = redact_pii(sig.get("quote", ""))
    return out


def render_markdown(snapshot: dict, mask_pii: bool = False) -> str:
    data = redact_snapshot(snapshot) if mask_pii else snapshot
    call = data["call"]
    report = data.get("report") or {}
    content = report.get("content") or {}
    lines = [
        f"# Báo cáo cuộc gọi: {call['title']}",
        "",
        f"- **Nhân viên tiếp nhận:** {call.get('agent_name') or 'Chưa gắn tên'}",
        f"- **Thời lượng:** {round(call['duration_ms'] / 1000, 1)} giây",
        f"- **Trạng thái đối chiếu:** {report.get('review_status', 'draft')}",
    ]
    if content.get("summary"):
        lines += ["", "## Tóm tắt tổng quan", content["summary"]]

    qa = content.get("agent_scorecard")
    if qa:
        final_s = report.get("final_qa_score")
        score_line = f"{qa['total_score']}/100 ({qa['grade']})"
        if final_s is not None:
            score_line += f" · **Điểm QA chốt:** {final_s}/100"
        lines += ["", f"## Chấm điểm nhân viên: {score_line}"]
        if qa.get("rubric_name"):
            lines.append(f"- **Bộ tiêu chí áp dụng:** {qa['rubric_name']}")
        for viol in qa.get("fatal_violations", []):
            lines.append(f"- **VI PHẠM ĐIỂM LIỆT — {viol['label']}:** {viol['reason']}")
        for crit in qa.get("criteria", []):
            lines.append(
                f"- **{crit['label']}:** {crit['score']}/{crit['max_score']} — {crit['reason']}"
            )
        if qa.get("coaching_tips"):
            lines += ["", "**Gợi ý cải thiện (Coaching):**"] + [
                f"- {tip}" for tip in qa["coaching_tips"]
            ]

    sent = content.get("customer_sentiment")
    if sent:
        traj = sent.get("trajectory") or {}
        lines += [
            "",
            f"## Cảm xúc khách hàng: {sent['label']} ({sent['score']}/100 · Rủi ro: {sent['escalation_risk']})",
            f"- **Diễn biến:** Đầu `{traj.get('opening', 'neutral')}` → Giữa `{traj.get('middle', 'neutral')}` → Cuối `{traj.get('closing', 'neutral')}`",
            f"- **Nhận định:** {sent.get('summary', '')}",
        ]

    for heading, key in [
        ("Ý chính", "key_points"),
        ("Điểm đã thống nhất", "decisions"),
        ("Việc cần làm (Action Items)", "actions"),
    ]:
        items = content.get(key) or []
        if items:
            lines += ["", f"## {heading}"]
            for pt in items:
                extra = ""
                if key == "actions":
                    meta = [x for x in (pt.get("assignee"), pt.get("due")) if x]
                    if meta:
                        extra = f" *({' · '.join(meta)})*"
                lines.append(f"- {pt['text']}{extra}")
    return "\n".join(lines) + "\n"


def render_qa_csv(rows: list, mask_pii: bool = False) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "call_id",
            "title",
            "agent_name",
            "duration_s",
            "provider",
            "review_status",
            "ai_qa_score",
            "final_qa_score",
            "effective_qa_score",
            "sentiment_label",
            "sentiment_score",
            "escalation_risk",
            "action_count",
            "summary",
            "review_note",
            "created_at",
        ]
    )
    for row in rows:
        summary = (
            redact_pii(str(row.get("summary", ""))) if mask_pii else str(row.get("summary", ""))
        )
        note = (
            redact_pii(str(row.get("review_note", "")))
            if mask_pii
            else str(row.get("review_note", ""))
        )
        writer.writerow(
            [
                row.get("call_id", row.get("id", "")),
                row.get("title", ""),
                row.get("agent_name", ""),
                row.get("duration_s", round(row.get("duration_ms", 0) / 1000, 1)),
                row.get("provider", ""),
                row.get("review_status", ""),
                row.get("ai_qa_score", row.get("qa_score", "")),
                row.get("final_qa_score", ""),
                row.get("effective_qa_score", ""),
                row.get("sentiment_label", ""),
                row.get("sentiment_score", ""),
                row.get("escalation_risk", ""),
                row.get("action_count", ""),
                summary,
                note,
                row.get("created_at", ""),
            ]
        )
    return buf.getvalue()
