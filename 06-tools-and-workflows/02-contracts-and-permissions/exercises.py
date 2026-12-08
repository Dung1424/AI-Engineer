"""Bài tự làm;đọc docstring và thử số nhỏ trước."""

from report_flow.schemas import ToolProposal


def parse_tool_call(payload, allowed_names):
    """Payload đúng ToolProposal(name/arguments),tên thuộc allowed_names. Trả dict;không chạy handler. Sai ValueError."""
    raise NotImplementedError("Tự viết parse_tool_call theo docstring.")
