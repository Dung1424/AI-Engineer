"""Schema Pydantic strict=True cho 5 công cụ tổng đài an toàn và API đầu vào."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ENGINE = "voice-realtime-v2"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class StartCallInput(StrictModel):
    mode: Literal["cloudflare", "demo"] = "cloudflare"
    voice: Literal["vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"] = "vi-VN-HoaiMyNeural"
    caller_name: str = Field(default="Khách hàng", min_length=2, max_length=80)


class TextTurnInput(StrictModel):
    text: str = Field(min_length=2, max_length=800)


class LookupOrderArgs(StrictModel):
    order_id: str = Field(pattern=r"^ORD-\d{3,6}$")


class CheckPolicyArgs(StrictModel):
    topic: Literal["refund", "warranty", "hours", "shipping"]


class BookAppointmentArgs(StrictModel):
    customer_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=8, max_length=20)
    slot: str = Field(min_length=4, max_length=60)
    reason: str = Field(min_length=4, max_length=200)


class CreateRefundRequestArgs(StrictModel):
    order_id: str = Field(pattern=r"^ORD-\d{3,6}$")
    reason: str = Field(min_length=5, max_length=300)


class TransferToHumanArgs(StrictModel):
    reason: str = Field(min_length=4, max_length=240)
    priority: Literal["normal", "high"] = "high"


class EndCallSummaryInput(StrictModel):
    reason: Optional[str] = Field(default=None, max_length=200)


TOOL_MODELS = {
    "lookup_order": LookupOrderArgs,
    "check_policy": CheckPolicyArgs,
    "book_appointment": BookAppointmentArgs,
    "create_refund_request": CreateRefundRequestArgs,
    "transfer_to_human": TransferToHumanArgs,
}

TOOL_DESCRIPTIONS = {
    "lookup_order": "Tra cứu thông tin thật của đơn hàng trong kho DB (tên khách, VIP/Thường, giá trị VND, số ngày mua, trừ tiền trùng/hàng hỏng).",
    "check_policy": "Tra chính sách cửa hàng theo chủ đề: refund (hoàn tiền 7 ngày), warranty (bảo hành), hours (giờ làm việc), shipping (giao hàng).",
    "book_appointment": "Đặt lịch hẹn kỹ thuật viên hoặc bảo hành vào DB (tự kiểm tra trùng khung giờ).",
    "create_refund_request": "Tạo phiếu YÊU CẦU hoàn tiền chờ quản lý duyệt cho đơn hàng đủ điều kiện (trừ tiền trùng hoặc hàng hỏng trong 7 ngày). Không tự chuyển tiền.",
    "transfer_to_human": "Chuyển máy nóng (Warm Transfer) sang tổng đài viên/quản lý thật kèm bản tóm tắt khi khách yêu cầu gặp người thật, quá bức xúc hoặc phát hiện gian lận.",
}


def tool_schemas():
    result = []
    for name, model in TOOL_MODELS.items():
        schema = model.model_json_schema()
        schema.pop("title", None)
        result.append(
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": TOOL_DESCRIPTIONS[name],
                    "parameters": schema,
                },
            }
        )
    return result
