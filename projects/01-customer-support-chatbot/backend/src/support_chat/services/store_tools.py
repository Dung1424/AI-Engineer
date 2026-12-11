"""Tool chỉ đọc; tra đơn phải khớp cả mã và email, không nhận SQL hoặc đường dẫn."""

import re

from pydantic import ValidationError

from support_chat.domain.entities import ToolResult
from support_chat.domain.schemas import OrderArguments, PolicyArguments


def verify_user_identifiers(arguments, history):
    """Chỉ cho tra đúng mã và email xuất hiện trong lời người dùng."""
    if not isinstance(arguments, dict):
        raise ValueError("Arguments phải là object.")
    user_text = "\n".join(row["content"] for row in history if row["role"] == "user").casefold()
    code, email = arguments.get("order_code"), arguments.get("email")
    if (
        not isinstance(code, str)
        or not isinstance(email, str)
        or code.casefold() not in set(re.findall(r"\bmay-[0-9]{4}\b", user_text))
        or email.casefold()
        not in set(re.findall(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", user_text))
    ):
        raise ValueError("Định danh phải do người dùng cung cấp.")


POLICIES = [
    {
        "id": "shipping",
        "title": "Giao hàng",
        "content": "Mây Store giao hàng tiêu chuẩn trong 2–4 ngày làm việc sau khi xác nhận đơn. Phí giao hàng 30.000đ; miễn phí cho đơn từ 500.000đ. Thời gian thực tế phụ thuộc địa chỉ nhận.",
    },
    {
        "id": "returns",
        "title": "Đổi trả",
        "content": "Được yêu cầu đổi trả trong 7 ngày kể từ khi nhận hàng nếu sản phẩm còn nguyên tem và chưa sử dụng. Hàng lỗi do cửa hàng được hỗ trợ phí gửi lại. Nhân viên xác nhận từng trường hợp; chatbot không tự duyệt hoàn tiền.",
    },
    {
        "id": "payment",
        "title": "Thanh toán",
        "content": "Cửa hàng chấp nhận chuyển khoản và thanh toán khi nhận hàng. Không cung cấp số tài khoản qua chatbot; sử dụng thông tin tại trang thanh toán chính thức. Không gửi mật khẩu hoặc mã OTP.",
    },
    {
        "id": "contact",
        "title": "Liên hệ",
        "content": "Nhân viên hỗ trợ từ 08:30 đến 17:30, thứ Hai đến thứ Bảy. Bạn có thể tạo yêu cầu hỗ trợ ngay trong giao diện. Đây là cửa hàng giả lập phục vụ học tập, không có tổng đài hay email thật.",
    },
]


class StoreTools:
    def __init__(self, order_repository):
        self.order_repository = order_repository
        self.schemas = {
            "get_store_policy": PolicyArguments,
            "lookup_order": OrderArguments,
        }

    def definitions(self):
        descriptions = {
            "get_store_policy": "Đọc chính sách chính thức của cửa hàng theo topic; dùng all nếu chưa rõ.",
            "lookup_order": "Tra cứu đơn khi người dùng đã cung cấp đúng mã MAY-xxxx và email đặt hàng. Không đoán email hoặc thử nhiều tài khoản.",
        }
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": descriptions[name],
                    "parameters": schema.model_json_schema(),
                },
            }
            for name, schema in self.schemas.items()
        ]

    def execute(self, name, arguments):
        if name not in self.schemas:
            raise ValueError("Tool không được cho phép.")
        try:
            args = self.schemas[name].model_validate(arguments)
        except ValidationError as exc:
            raise ValueError("Đầu vào tool không hợp lệ.") from exc
        if name == "get_store_policy":
            policies = [row for row in POLICIES if args.topic == "all" or row["id"] == args.topic]
            return ToolResult(
                name,
                {"policies": policies},
                {"type": "policy", "title": "Chính sách Mây Store", "items": policies},
            )
        data = self.order_repository.find(args.order_code, args.email)
        if data is None:
            return ToolResult(
                name,
                {"found": False, "message": "Không tìm thấy đơn khớp thông tin đã cung cấp."},
                {"type": "order", "title": "Kết quả tra cứu đơn", "found": False},
            )
        return ToolResult(name, data, {"type": "order", "title": data["order_code"], **data})
