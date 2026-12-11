"""Xử lý yêu cầu có giới hạn: lấy định danh từ lời khách và dựng nội dung từ nguồn tin cậy."""

import re
from dataclasses import dataclass
from typing import Optional, Protocol

from support_chat.domain.request_intents import IntentPlan

MESSAGES = {
    "ask_order_code": "Bạn cho biết mã đơn cần tra cứu nhé.",
    "ask_single_order": "Bạn muốn tra đơn nào? Vui lòng chọn một mã đơn cho lượt này.",
    "outside_scope": "Mình chỉ hỗ trợ chính sách và đơn hàng; không có quyền đọc file hoặc chạy lệnh.",
    "not_found": "Chưa tìm thấy thông tin bạn được phép xem.",
    "greeting": "Chào bạn, mình hỗ trợ chính sách và tình trạng đơn hàng.",
}
ORDER_CODE_PATTERN = r"(?<![\w-])MAY-[0-9]{4}(?![\w-])"
WORKFLOW_REVISION = "bounded_intent.1"


@dataclass(frozen=True)
class SourceSnapshot:
    """Nội dung do adapter dữ liệu cung cấp, tuyệt đối không nhận từ đầu ra model."""

    kind: str
    resource_key: str
    source_id: str
    content: str
    section_id: Optional[str] = None


class ScopedDataSource(Protocol):
    """Adapter phải gắn phạm vi người dùng và kiểm quyền trước khi trả bản ghi."""

    def read_policy(self, topic: str) -> Optional[SourceSnapshot]: ...

    def read_order(self, order_code: str) -> Optional[SourceSnapshot]: ...


@dataclass(frozen=True)
class WorkflowReply:
    content: str
    blocks: list
    sources: list
    reads: list
    order_codes: list


def extract_order_codes(question):
    """Lấy mã nguyên token trong câu khách, bỏ qua mã nằm trong địa chỉ email."""
    without_emails = re.sub(r"[\w.+%\-]+@[\w.\-]+\.[a-zA-Z]{2,}", " ", question)
    codes = re.findall(ORDER_CODE_PATTERN, without_emails, re.IGNORECASE)
    return list(dict.fromkeys(code.upper() for code in codes))


class IntentWorkflow:
    def __init__(self, data_source: ScopedDataSource, max_reads=6):
        if type(max_reads) is not int or not 1 <= max_reads <= 10:
            raise ValueError("Ngân sách đọc nguồn phải từ 1 đến 10.")
        self.data_source = data_source
        self.max_reads = max_reads

    def run(self, plan: IntentPlan, question: str) -> WorkflowReply:
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            raise ValueError("Câu hỏi phải có nội dung và không quá 2.000 ký tự.")
        # Kiểm lại toàn bộ kế hoạch trước khi đọc bất kỳ nguồn nào.
        plan = IntentPlan.model_validate(plan.model_dump())
        keys = set()
        codes = extract_order_codes(question)
        read_count = 0
        for request in plan.requests:
            if request.evidence not in question:
                raise ValueError("Đoạn căn cứ không có nguyên văn trong câu hỏi.")
            key = (request.kind, request.topic)
            if key in keys:
                raise ValueError("Kế hoạch có ý định bị lặp.")
            keys.add(key)
            read_count += request.kind == "policy" or (
                request.kind == "order_status" and len(codes) == 1
            )
        if read_count > self.max_reads:
            raise ValueError("Yêu cầu vượt ngân sách đọc nguồn của lượt.")

        blocks, contents, sources, reads = [], [], [], []

        def fixed(kind, template_code):
            blocks.append(
                {
                    "kind": kind,
                    "source_id": None,
                    "section_id": None,
                    "template_code": template_code,
                }
            )
            contents.append(MESSAGES[template_code])

        for request in plan.requests:
            if request.kind == "greeting":
                fixed("greeting", "greeting")
                continue
            if request.kind == "unsupported":
                fixed("unavailable", "outside_scope")
                continue
            if request.kind == "order_status" and len(codes) != 1:
                fixed("clarification", "ask_order_code" if not codes else "ask_single_order")
                continue
            resource_key = request.topic if request.kind == "policy" else codes[0]
            reads.append(
                {
                    "name": "get_store_policy" if request.kind == "policy" else "get_order_status",
                    "arguments": {"topic": resource_key}
                    if request.kind == "policy"
                    else {"order_code": resource_key},
                }
            )
            snapshot = (
                self.data_source.read_policy(resource_key)
                if request.kind == "policy"
                else self.data_source.read_order(resource_key)
            )
            if snapshot is None:
                fixed("unavailable", "not_found")
                continue
            if (
                not isinstance(snapshot, SourceSnapshot)
                or snapshot.kind != request.kind
                or snapshot.resource_key != resource_key
                or not isinstance(snapshot.source_id, str)
                or not snapshot.source_id.strip()
                or len(snapshot.source_id) > 160
                or not isinstance(snapshot.content, str)
                or not snapshot.content.strip()
                or len(snapshot.content) > 8000
                or (
                    request.kind == "policy"
                    and (
                        not isinstance(snapshot.section_id, str) or not snapshot.section_id.strip()
                    )
                )
                or (request.kind == "order_status" and snapshot.section_id is not None)
            ):
                raise ValueError("Nguồn không khớp yêu cầu hoặc không đủ dữ liệu để hiển thị.")
            blocks.append(
                {
                    "kind": request.kind,
                    "source_id": snapshot.source_id,
                    "section_id": snapshot.section_id,
                    "template_code": None,
                }
            )
            contents.append(snapshot.content)
            sources.append(snapshot)
        content = "\n\n".join(contents)
        if len(content) > 8000:
            raise ValueError("Nội dung trả lời vượt giới hạn 8.000 ký tự.")
        return WorkflowReply(content, blocks, sources, reads, codes)
