"""Tool chỉ đọc nguồn đã công bố và đơn thuộc tài khoản; không nhận SQL hoặc đường dẫn."""

import re

from pydantic import ValidationError

from support_chat.domain.entities import ToolResult
from support_chat.domain.schemas import OrderArguments, PolicyArguments


def verify_user_identifiers(arguments, history):
    """Chỉ cho tra đúng mã và email xuất hiện trong lời người dùng."""
    if not isinstance(arguments, dict):
        raise ValueError("Arguments phải là object.")
    user_text = "\n".join(row["content"] for row in history if row["role"] == "user").casefold()
    code = arguments.get("order_code")
    if (
        set(arguments) != {"order_code"}
        or not isinstance(code, str)
        or code.casefold() not in set(re.findall(r"(?<![\w-])may-[0-9]{4}(?![\w-])", user_text))
    ):
        raise ValueError("Mã đơn phải do người dùng cung cấp.")


class StoreTools:
    def __init__(self, order_repository, policy_service=None):
        from support_chat.repositories.policies import PolicyRepository
        from support_chat.services.policies import PolicyService

        self.order_repository = order_repository
        self.policy_service = policy_service or PolicyService(
            PolicyRepository(order_repository.session_factory)
        )
        self.schemas = {
            "get_store_policy": PolicyArguments,
            "lookup_order": OrderArguments,
        }

    def definitions(self):
        descriptions = {
            "get_store_policy": "Đọc chính sách chính thức của cửa hàng theo topic; dùng all nếu chưa rõ.",
            "lookup_order": "Tra cứu đơn khi người dùng đã cung cấp đúng mã MAY-xxxx. Backend kiểm chủ đơn từ tài khoản đăng nhập, không nhận customer_id hoặc email từ model.",
        }
        definitions = [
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
        topics = ["all"] + [row["id"] for row in self.policy_service.published()]
        definitions[0]["function"]["parameters"]["properties"]["topic"]["enum"] = topics
        return definitions

    def execute(self, name, arguments, actor=None):
        if name not in self.schemas:
            raise ValueError("Tool không được cho phép.")
        try:
            args = self.schemas[name].model_validate(arguments)
        except ValidationError as exc:
            raise ValueError("Đầu vào tool không hợp lệ.") from exc
        if name == "get_store_policy":
            policies = self.policy_service.published(args.topic)
            return ToolResult(
                name,
                {"policies": policies},
                {"type": "policy", "title": "Chính sách Mây Store", "items": policies},
            )
        data = self.order_repository.find(args.order_code, actor)
        if data is None:
            return ToolResult(
                name,
                {"found": False, "message": "Không tìm thấy đơn khớp thông tin đã cung cấp."},
                {"type": "order", "title": "Kết quả tra cứu đơn", "found": False},
            )
        return ToolResult(name, data, {"type": "order", "title": data["order_code"], **data})
