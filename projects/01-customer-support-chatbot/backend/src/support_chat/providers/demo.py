"""Kịch bản thử luồng có nhãn demo; không giả làm câu trả lời từ LLM."""

import re
import unicodedata

from support_chat.domain.entities import BotReply
from support_chat.services.tool_executor import ToolExecutor


def normalize(value):
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value.lower())
        if unicodedata.category(char) != "Mn"
    ).replace("đ", "d")


class DemoProvider:
    def __init__(self, tools, max_tool_calls=6):
        self.executor = ToolExecutor(tools, max_tool_calls)

    def reply(self, history, actor=None):
        execution = self.executor.start_turn(history, actor)
        content = history[-1]["content"]
        query = normalize(content)
        recent = "\n".join(row["content"] for row in history[-8:] if row["role"] == "user")
        codes = re.findall(r"\bMAY-\d{4}\b", recent.upper())
        if any(word in query for word in ["don hang", "ma don", "may-", "email"]) or "@" in content:
            if not codes:
                return BotReply(
                    "Bạn gửi giúp mình mã đơn dạng MAY-xxxx nhé. Mình chỉ tra đơn thuộc tài khoản bạn đang đăng nhập."
                )
            result = execution.execute("lookup_order", {"order_code": codes[-1]})
            data = result.data
            if not data["found"]:
                answer = "Mình chưa tìm thấy đơn trong phạm vi tài khoản của bạn. Bạn kiểm tra lại mã đơn hoặc chọn “Nhờ nhân viên hỗ trợ” nhé."
            else:
                amount = f"{int(data['total']):,}".replace(",", ".")
                answer = (
                    f"Đơn {data['order_code']} của bạn: {data['status']}.\n\n"
                    f"Sản phẩm: {data['description']}.\nTổng đơn: {amount}đ.\n"
                    f"Dự kiến nhận hàng: {data['expected_delivery']}.\n\n"
                    "Thông tin này được lấy trực tiếp từ dữ liệu đơn hàng giả lập của cửa hàng."
                )
            return BotReply(answer, [result.source], 1, 0)
        topic = next(
            (
                topic
                for words, topic in [
                    (["doi tra", "hoan tien", "tra hang", "loi san pham"], "returns"),
                    (["giao hang", "van chuyen", "ship", "mien phi"], "shipping"),
                    (["thanh toan", "chuyen khoan", "cod"], "payment"),
                    (["lien he", "nhan vien", "hotline", "mo cua"], "contact"),
                    (["chinh sach"], "all"),
                ]
                if any(word in query for word in words)
            ),
            None,
        )
        if topic:
            result = execution.execute("get_store_policy", {"topic": topic})
            answer = (
                "\n\n".join(row["content"] for row in result.data["policies"])
                or "Chưa có chính sách được công bố cho nội dung này. Bạn có thể nhờ nhân viên hỗ trợ."
            )
            return BotReply(answer, [result.source], 1, 0)
        return BotReply(
            "Chào bạn, mình là trợ lý của Mây Store. Mình có thể giúp bạn xem chính sách giao hàng, đổi trả, thanh toán và tra cứu đơn hàng. Bạn cần hỗ trợ nội dung nào?"
        )
