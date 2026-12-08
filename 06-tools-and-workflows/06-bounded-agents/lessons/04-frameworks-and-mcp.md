# Bài 06.04 — Đặt framework và MCP vào đúng vai trò

## Các tầng khác nhau

Python core làm rõ registry, state, transaction và loop. LangChain cung cấp abstraction/integration cho ứng dụng/agent trong hệ sinh thái đó. LangGraph tập trung orchestration graph/state, persistence và fault tolerance theo API/version. Eino là framework LLM/AI ứng dụng trong Go.

MCP là giao thức nối ứng dụng AI với nguồn/công cụ bên ngoài, không tự là planner hoặc workflow engine. Có thể dùng MCP tools trong workflow, nhưng quyền, validation và effect semantics vẫn cần thiết kế.

## Framework không xóa crash gap

Retry node có thể chạy lại code. Effect ngoài checkpoint cần idempotency/reconciliation riêng. Không suy thư viện có chữ durable thì email/payment tự exactly-once.

Chặng không bắt cài mọi framework. Nguồn chính thức cho phép tìm hiểu sau khi đã biết nhu cầu; code nhỏ rõ có thể là baseline trước khi thêm runtime.

## Chọn từ yêu cầu

Graph/state phức tạp có thể cần runtime hỗ trợ; backend Go có thể khảo sát Eino. So bằng khả năng kiểm chứng, ngôn ngữ, tích hợp và vận hành, không xếp hạng chung thiếu bối cảnh.

## Tự làm

**06.04A.** MCP có tự là agent planner không?

**06.04B.** Framework durable có loại bỏ nhu cầu idempotency effect ngoài không?

[Lời giải theo mã 06.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn đúng tầng công cụ và giữ trách nhiệm ứng dụng.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/03-connect-a-real-planner.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/01-events-and-audit.md)
