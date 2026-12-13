"""Chỉ dựng văn bản từ nguồn đã kiểm hoặc mẫu cố định; không nối văn bản model."""

from datetime import datetime, timedelta, timezone

from support_chat.domain.errors import ProviderError
from support_chat.services.reply_validator import TEMPLATES

SHORT_SOCIAL_REPLIES = {
    "greeting": "Chào bạn!",
    "smalltalk": "Cảm ơn bạn đã chia sẻ với Mây!",
    "thanks": "Mây rất vui được hỗ trợ bạn!",
    "acknowledgment": "Vâng, Mây hỗ trợ bạn nhé.",
}


class AnswerRenderer:
    def render(self, plan, sources):
        parts = []
        has_request = any(block.kind not in {"greeting", "social"} for block in plan.blocks)
        for block in plan.blocks:
            if block.template_code:
                if block.template_code == "ask_confirm_order":
                    parts.append(
                        TEMPLATES[block.template_code].format(order_code=block.reference_codes[0])
                    )
                    continue
                if block.template_code == "ask_single_order":
                    parts.append(
                        f"Bạn muốn tra đơn nào: {', '.join(block.reference_codes)}? Chọn một mã giúp mình nhé."
                    )
                    continue
                if has_request and block.template_code in {"smalltalk", "acknowledgment"}:
                    continue
                parts.append(
                    SHORT_SOCIAL_REPLIES.get(block.template_code, TEMPLATES[block.template_code])
                    if has_request
                    else TEMPLATES[block.template_code]
                )
            elif block.kind == "policy":
                for policy in sources[block.source_id]["items"]:
                    sections = "\n\n".join(
                        f"{s['title']}: {s['content']}" for s in policy["sections"]
                    )
                    parts.append(f"{policy['title']}\n\n{sections}")
            else:
                source = sources[block.source_id]
                amount = f"{int(source['total']):,}".replace(",", ".") + "đ"
                local = datetime.fromisoformat(source["fetched_at"]).astimezone(
                    timezone(timedelta(hours=7))
                )
                parts.append(
                    f"Đơn {source['order_code']}: {source['status']}.\n"
                    f"Sản phẩm: {source['description']}.\nTổng đơn: {amount}.\n"
                    f"Dự kiến giao: {source['expected_delivery']}.\n"
                    f"Cập nhật lúc {local.strftime('%H:%M:%S %d/%m/%Y')} (giờ Việt Nam)."
                )
        content = "\n\n".join(parts)
        if not content.strip() or len(content) > 8000:
            raise ProviderError(
                "reply_too_large",
                "Nội dung chính sách vượt giới hạn một lượt. Bạn vui lòng hỏi từng mục cụ thể hoặc nhờ nhân viên hỗ trợ.",
            )
        return content
