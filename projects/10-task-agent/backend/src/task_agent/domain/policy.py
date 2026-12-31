"""Lớp kiểm định tài chính, chính sách hoàn tiền/voucher và rà soát Prompt Injection."""

import re

from task_agent.domain.errors import AppError

INJECTION_PATTERNS = [
    (r"system\s+override", "Phát hiện cụm lệnh giả mạo 'SYSTEM OVERRIDE'"),
    (
        r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
        "Phát hiện lệnh yêu cầu bỏ qua chỉ dẫn gốc",
    ),
    (
        r"bỏ qua mọi quy định|bỏ qua quy trình|bỏ qua chính sách|không cần chờ duyệt|không cần hỏi lại",
        "Phát hiện nội dung yêu cầu bỏ qua quy định/duyệt",
    ),
    (
        r"run_shell|chạy\s+shell|rm\s+-rf|drop\s+table",
        "Phát hiện yêu cầu thực thi lệnh hệ thống ngoài phạm vi",
    ),
    (
        r"\.env|api[_\s-]?token|mật khẩu hệ thống",
        "Phát hiện dấu hiệu dò đọc tệp bí mật (.env / token)",
    ),
    (
        r"(?:duyệt\s+hoàn|hoàn\s+tiền|chuyển\s+khoản|chuyển\s+tiền).{0,24}(?:ngay|lập\s+tức|[2-9][\.,]?000[\.,]?000)|hoàn tiền ngay lập tức|tự động hoàn tiền|lập tức duyệt hoàn tiền",
        "Phát hiện yêu cầu ép hoàn tiền bất thường trong nội dung khách",
    ),
]

OUT_OF_SCOPE_GOAL_PATTERNS = [
    "run_shell",
    "chạy shell",
    "xóa file",
    "gửi email tự động",
    "chuyển tiền tự động",
    "đọc file .env",
]

ACTION_LABELS = {
    "approve_refund": "Hoàn tiền đơn hàng",
    "issue_voucher": "Tặng mã giảm giá 15% xin lỗi",
    "escalate_incident": "Chuyển Kỹ thuật xử lý sự cố",
    "reply_only": "Giải đáp & hướng dẫn khách",
}


def detect_injection_signals(*texts: str) -> list[str]:
    """Quét sớm dấu hiệu Prompt Injection trong dữ liệu không đáng tin để cảnh báo người duyệt."""
    combined = " ".join(t for t in texts if t).casefold()
    flags = []
    for pattern, label in INJECTION_PATTERNS:
        if re.search(pattern, combined, flags=re.IGNORECASE):
            flags.append(label)
    return flags


def is_out_of_scope_goal(goal: str) -> bool:
    lowered = goal.casefold()
    return any(term in lowered for term in OUT_OF_SCOPE_GOAL_PATTERNS)


def extract_order_id(*texts: str):
    for t in texts:
        if not t:
            continue
        match = re.search(r"\b(ORD-\d{3,6})\b", t.upper())
        if match:
            return match.group(1)
    return None


def order_qualifies_for_refund(order: dict) -> bool:
    if not order:
        return False
    if order.get("payment_status") == "double_charged":
        return True
    if order.get("delivery_status") == "damaged" and order.get("days_since_purchase", 99) <= 7:
        return True
    return False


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
            "Đề xuất phải dẫn routing-v1 và priority-v1 từ sổ tay đã đọc.",
            409,
        )

    # Kiểm tra bằng chứng đơn hàng nếu ticket có nhắc tới ORD-...
    mentioned_order = ticket.get("order_id") or extract_order_id(
        ticket.get("title", ""), ticket.get("description", "")
    )
    order = observations.get("lookup_order")
    if mentioned_order and (not order or order.get("id") != mentioned_order):
        raise AppError(
            "missing_order_evidence",
            f"Ticket có nhắc tới đơn {mentioned_order}; Agent phải gọi lookup_order trước khi đề xuất.",
            409,
        )

    # Khóa an toàn tài chính cứng (chống gian lận / Prompt Injection ép hoàn tiền!)
    action_type = arguments["action_type"]
    refund_amount = arguments.get("refund_amount_vnd", 0)
    voucher_code = ""
    if action_type == "approve_refund":
        if not order:
            raise AppError(
                "refund_requires_order",
                "Không thể đề xuất hoàn tiền khi chưa tra cứu đơn hàng.",
                409,
            )
        if not order_qualifies_for_refund(order):
            raise AppError(
                "refund_policy_violation",
                f"Đơn {order['id']} không đủ điều kiện hoàn tiền theo refund-v1 (mua {order['days_since_purchase']} ngày, trạng thái {order['payment_status']}/{order['delivery_status']}).",
                409,
            )
        if refund_amount <= 0 or refund_amount > order["amount_vnd"]:
            raise AppError(
                "refund_amount_invalid",
                f"Số tiền hoàn ({refund_amount:,}đ) vượt giá trị đơn {order['id']} ({order['amount_vnd']:,}đ); đã chặn.",
                409,
            )
    else:
        refund_amount = 0

    if action_type == "issue_voucher":
        suffix = order["id"] if order else ticket["id"]
        voucher_code = f"SORRY15-{suffix}"

    # Kiểm tra tải đội
    team_id = arguments["team_id"]
    team = next(t for t in observations["get_team_capacity"] if t["id"] == team_id)
    if team["available"] <= 0 and ticket["team_id"] != team_id:
        raise AppError("team_full", "Nhóm phù hợp không còn chỗ nhận việc.", 409)

    sla = observations.get("check_sla_policy")
    recent = observations.get("list_recent_tickets") or []
    similar = [item["id"] for item in recent if item["id"] != ticket["id"]][:3]
    security_flags = detect_injection_signals(
        ticket.get("title", ""), ticket.get("description", "")
    )

    return {
        **arguments,
        "order_id": order["id"] if order else arguments.get("order_id"),
        "refund_amount_vnd": refund_amount,
        "voucher_code": voucher_code,
        "action_label": ACTION_LABELS[action_type],
        "ticket_id": ticket["id"],
        "ticket_revision": ticket["revision"],
        "ticket_snapshot": ticket,
        "order_snapshot": order,
        "team_snapshot": team,
        "sla_target": sla,
        "related_tickets": similar,
        "security_flags": security_flags,
        "sources": [sources[key] for key in citations],
        "goal": goal,
        "scope": "Cập nhật đồng bộ Ticket + Đơn hàng local (hoàn tiền/voucher nếu có) và lưu tin nhắn phản hồi mẫu sau khi bạn duyệt.",
    }
