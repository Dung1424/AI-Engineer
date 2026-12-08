# Bài 06.03 — Kết nối planner thật

## Thêm model mà giữ nguyên ranh giới

Khi Ollama đã chạy và có model hỗ trợ tools, đặt OLLAMA_CHAT_MODEL rồi chạy agent_demo --planner ollama. Core workflow CSV không phụ thuộc nhánh này.

Adapter gửi /api/chat, stream=false, tools schemas và messages. Giữ assistant tool_calls và tool result đúng giao thức trước lượt sau; không chỉ nối một câu chung chung “tool thành công”.

## Không nâng quyền từ metadata

ToolProposal nhận tên/arguments cần thiết. Metadata/index provider không mở quyền mới. Allowlist/schema/context vẫn do app kiểm; model không có review/publish trong tool definitions.

Môi trường đối chiếu chưa có Ollama chạy. Adapter được kiểm bằng mock và loop bằng scripted planner, chưa có số đo tool selection của model thật. Lỗi provider không fallback ngầm.

## Đánh giá sau kết nối

Thử trình tự đúng, arguments sai, không cần tool, loop, tool ngoài quyền và final text sai số. Ghi model/digest/config, budget và kết quả; không lấy một call thành công làm chất lượng agent chung.

## Tự làm

**06.03A.** Ollama planner có tự có quyền publish không?

**06.03B.** Mock pass có thay đánh giá model thật không?

[Lời giải theo mã 06.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Kết nối đúng giao thức và giữ quyền/budget độc lập model.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/02-budgets-and-final-verification.md) · [Bài tiếp](../../06-bounded-agents/lessons/04-frameworks-and-mcp.md)
