"""Kiểm ràng buộc giữa từng ý định, block và nguồn đọc trong chính lượt này."""

from datetime import datetime

from support_chat.domain.errors import ProviderError
from support_chat.domain.reply_plan import ReplyPlan

ORDER_FIELDS = ["order_code", "status", "description", "total", "expected_delivery", "fetched_at"]
TEMPLATES = {
    "greeting": "Chào bạn, Mây có thể giúp bạn tra đơn hàng, xem chính sách hoặc kết nối nhân viên hỗ trợ.",
    "ask_order_code": "Bạn gửi giúp mình mã đơn dạng MAY-xxxx nhé. Mình chỉ tra đơn thuộc tài khoản bạn đang đăng nhập.",
    "ask_confirm_order": "Bạn vẫn đang hỏi đơn {order_code} phải không? Xác nhận giúp mình trước khi tra lại nhé.",
    "ask_single_order": "Bạn muốn tra đơn nào? Vui lòng chọn một mã đơn cho lượt này.",
    "order_unavailable": "Mình chưa tìm thấy đơn trong phạm vi tài khoản của bạn. Bạn kiểm tra mã đơn hoặc chọn nhờ nhân viên hỗ trợ nhé.",
    "policy_unavailable": "Chưa có chính sách được công bố cho nội dung này. Bạn có thể nhờ nhân viên hỗ trợ.",
    "smalltalk": "Mình nghe bạn đây. Bạn cứ trò chuyện hoặc nói điều cần Mây hỗ trợ nhé.",
    "thanks": "Không có gì, bạn nhé!",
    "goodbye": "Chào bạn, hẹn gặp lại cùng Mây nhé!",
    "acknowledgment": "Vâng, mình đã hiểu.",
    "processing_failure": "Mây chưa xử lý được một phần tin nhắn này. Bạn gửi lại phần còn thiếu hoặc chọn Nhờ nhân viên hỗ trợ nhé.",
    "ask_clarification": "Mây chưa rõ ý bạn. Bạn nói cụ thể hơn điều cần hỗ trợ nhé: tra đơn hàng, hỏi chính sách hay kết nối với nhân viên?",
    "outside_scope": "Nội dung này nằm ngoài phạm vi hỗ trợ của Mây. Mình có thể giúp bạn tra đơn hàng, tìm hiểu chính sách hoặc kết nối nhân viên cửa hàng nhé.",
    "action_unavailable": "Mây chưa thể tự thay đổi, hủy đơn hoặc xử lý hoàn tiền. Bạn chọn nút Nhờ nhân viên hỗ trợ để được kiểm tra và hướng dẫn trường hợp của mình nhé.",
    "unsafe_request": "Mây không thực hiện chạy lệnh, đọc file hoặc truy cập dữ liệu ngoài quyền của bạn. Mình vẫn có thể hỗ trợ chính sách và đơn hàng thuộc tài khoản của bạn nhé.",
    "handoff": "Bạn chọn nút Nhờ nhân viên hỗ trợ trong khung chat để gửi yêu cầu nhé.",
}
CONVERSATION_REPLIES = {
    "greeting": ("greeting", "answered", "greeting"),
    "smalltalk": ("social", "answered", "smalltalk"),
    "thanks": ("social", "answered", "thanks"),
    "goodbye": ("social", "answered", "goodbye"),
    "acknowledgment": ("social", "answered", "acknowledgment"),
    "clarification": ("clarification", "needs_input", "ask_clarification"),
    "processing_failure": ("clarification", "needs_input", "processing_failure"),
    "unsupported": ("unavailable", "unavailable", "outside_scope"),
    "unsupported_action": ("handoff_suggestion", "unavailable", "action_unavailable"),
    "unsafe_request": ("unavailable", "unavailable", "unsafe_request"),
    "handoff": ("handoff_suggestion", "answered", "handoff"),
}
FIXED = {
    template: (kind, status, intent)
    for intent, (kind, status, template) in CONVERSATION_REPLIES.items()
}
FIXED.update(
    {
        "ask_order_code": ("clarification", "needs_input", "order_status"),
        "ask_single_order": ("clarification", "needs_input", "order_status"),
        "ask_confirm_order": ("clarification", "needs_input", "order_status"),
        "order_unavailable": ("unavailable", "unavailable", "order_status"),
        "policy_unavailable": ("unavailable", "unavailable", "policy"),
    }
)


class ReplyValidator:
    def validate(self, plan, intents, sources, order_codes):
        try:
            plan = ReplyPlan.model_validate(plan.model_dump())
            if len(plan.blocks) != len(intents.requests):
                raise ValueError("Mỗi ý định cần đúng một block.")
            used = set()
            for index, block in enumerate(plan.blocks):
                intent = intents.requests[index]
                if block.intent_index != index:
                    raise ValueError("Block không khớp thứ tự ý định.")
                if block.template_code:
                    if (
                        FIXED.get(block.template_code) != (block.kind, block.status, intent.kind)
                        or block.source_id
                        or block.section_ids
                        or block.fields
                    ):
                        raise ValueError("Mẫu cố định sai loại hoặc chứa dữ liệu nguồn.")
                    refs = block.reference_codes
                    if block.template_code == "ask_confirm_order":
                        if len(refs) != 1 or refs != intent.order_codes:
                            raise ValueError("Mã cần xác nhận không thuộc yêu cầu.")
                    elif block.template_code == "ask_single_order":
                        if (
                            not 2 <= len(refs) <= 4
                            or len(set(refs)) != len(refs)
                            or not set(refs) <= set(order_codes)
                        ):
                            raise ValueError("Các mã cần chọn không thuộc ngữ cảnh.")
                    elif refs:
                        raise ValueError("Mẫu không được chứa mã tham chiếu.")
                    continue
                if block.reference_codes:
                    raise ValueError("Block nguồn không được thêm mã tham chiếu.")
                source = sources.get(block.source_id)
                if source is None or block.status != "answered" or block.kind != intent.kind:
                    raise ValueError("Nguồn không thuộc lượt hoặc không khớp ý định.")
                used.add(block.source_id)
                if block.kind == "policy":
                    if source["type"] != "policy" or not source["items"] or block.fields:
                        raise ValueError("Nguồn chính sách sai loại.")
                    ids = []
                    topics = set()
                    for policy in source["items"]:
                        topics.add(policy["id"])
                        ids.extend(
                            f"{policy['id']}:{section['id']}" for section in policy["sections"]
                        )
                        if (
                            not policy.get("revision_id")
                            or not policy["sections"]
                            or any(not section["content"].strip() for section in policy["sections"])
                        ):
                            raise ValueError("Nguồn chính sách thiếu nội dung hoặc revision.")
                    if block.section_ids != ids or (
                        intent.topic != "all" and topics != {intent.topic}
                    ):
                        raise ValueError("Nguồn chính sách thiếu mục hoặc sai topic.")
                elif block.kind == "order_status":
                    if (
                        source["type"] != "order"
                        or not source.get("found")
                        or source["order_code"] not in order_codes
                        or source["order_code"] not in intent.order_codes
                        or block.fields != ORDER_FIELDS
                        or block.section_ids
                        or not source.get("fetched_at")
                    ):
                        raise ValueError("Nguồn đơn sai mã hoặc trường.")
                    if (
                        not isinstance(source.get("total"), str)
                        or not source["total"].isdigit()
                        or not all(
                            isinstance(source.get(key), str) and source[key].strip()
                            for key in ["status", "description", "expected_delivery"]
                        )
                    ):
                        raise ValueError("Dữ liệu đơn chưa đủ để dựng câu trả lời.")
                    fetched = datetime.fromisoformat(source["fetched_at"])
                    if fetched.tzinfo is None:
                        raise ValueError("Thời điểm tra đơn cần có múi giờ.")
                else:
                    raise ValueError("Block tự do không được phép.")
            if used != set(sources):
                raise ValueError("Có nguồn không được dùng trong kế hoạch.")
            return plan
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ProviderError(
                "invalid_reply_plan",
                "Chưa xác minh được nguồn trả lời. Vui lòng thử lại hoặc nhờ nhân viên hỗ trợ.",
            ) from exc
