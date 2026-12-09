"""Kiểm đề xuất bằng dữ liệu đã đọc; prompt không thay thế quyền thực thi."""

from task_agent.domain.errors import AppError


def prepare_proposal(arguments, observations, goal):
    if not all(
        name in observations for name in ["get_ticket", "search_handbook", "get_team_capacity"]
    ):
        raise AppError(
            "missing_evidence", "Cần đọc ticket, quy định và tải nhóm trước khi đề xuất.", 409
        )
    ticket = observations["get_ticket"]
    sources = {doc["id"]: doc for doc in observations["search_handbook"]}
    citations = arguments["citation_ids"]
    if (
        len(set(citations)) != len(citations)
        or not set(citations).issubset(sources)
        or not {"routing-v1", "priority-v1"}.issubset(citations)
    ):
        raise AppError(
            "invalid_citations",
            "Đề xuất phải dẫn routing-v1 và priority-v1 từ quy định đã đọc.",
            409,
        )
    expected_team = {"technical": "engineering", "billing": "billing", "support": "care"}[
        ticket["category"]
    ]
    expected_priority = "high" if ticket["severity"] == "urgent" else "normal"
    if arguments["team_id"] != expected_team or arguments["priority"] != expected_priority:
        raise AppError(
            "policy_mismatch",
            "Nhóm hoặc ưu tiên không khớp quy định; không tạo đề xuất để ghi.",
            409,
        )
    team = next(t for t in observations["get_team_capacity"] if t["id"] == expected_team)
    if team["available"] <= 0 and ticket["team_id"] != expected_team:
        raise AppError("team_full", "Nhóm phù hợp không còn chỗ nhận việc.", 409)
    return {
        **arguments,
        "ticket_id": ticket["id"],
        "ticket_revision": ticket["revision"],
        "ticket_snapshot": ticket,
        "team_snapshot": team,
        "sources": [sources[key] for key in citations],
        "goal": goal,
        "scope": "Chỉ cập nhật nhóm, ưu tiên và ghi chú nội bộ của ticket local. Không gửi email, không hoàn tiền.",
    }
