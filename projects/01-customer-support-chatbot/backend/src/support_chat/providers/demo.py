"""Kịch bản thử luồng có nhãn demo; không giả làm câu trả lời từ LLM."""

import re
import unicodedata

from support_chat.domain.entities import BotReply


def normalize(value):
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value.lower())
        if unicodedata.category(char) != "Mn"
    ).replace("đ", "d")


class DemoProvider:
    def __init__(self, tools):
        self.tools = tools

    def reply(self, history):
        content = history[-1]["content"]
        query = normalize(content)
        recent = "\n".join(row["content"] for row in history[-8:] if row["role"] == "user")
        codes = re.findall(r"\bMAY-\d{4}\b", recent.upper())
        emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", recent)
        if any(word in query for word in ["don hang", "ma don", "may-", "email"]) or "@" in content:
            if not codes or not emails:
                return BotReply(
                    "Bạn gửi giúp mình mã đơn dạng MAY-xxxx và email đặt hàng nhé. Cần khớp cả hai thông tin mới tra cứu được trạng thái đơn."
                )
            result = self.tools.execute(
                "lookup_order", {"order_code": codes[-1], "email": emails[-1]}
            )
            data = result.data
            if not data["found"]:
                answer = "Mình chưa tìm thấy đơn khớp mã và email bạn cung cấp. Bạn kiểm tra lại hai thông tin hoặc chọn “Nhờ nhân viên hỗ trợ” nhé."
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
            result = self.tools.execute("get_store_policy", {"topic": topic})
            answer = "\n\n".join(row["content"] for row in result.data["policies"])
            return BotReply(answer, [result.source], 1, 0)
        return BotReply(
            "Chào bạn, mình là trợ lý của Mây Store. Mình có thể giúp bạn xem chính sách giao hàng, đổi trả, thanh toán và tra cứu đơn hàng. Bạn cần hỗ trợ nội dung nào?"
        )
