"""Đáp án proposal shape/allowlist;schema riêng của từng tool là bước sau."""

from report_flow.schemas import ToolProposal


def parse_tool_call(payload, allowed_names):
    """Payload đúng ToolProposal(name/arguments),tên thuộc allowed_names. Trả dict;không chạy handler. Sai ValueError."""
    proposal = ToolProposal.model_validate(payload)
    if proposal.name not in allowed_names:
        raise ValueError("Tool ngoài quyền.")
    return proposal.model_dump()
