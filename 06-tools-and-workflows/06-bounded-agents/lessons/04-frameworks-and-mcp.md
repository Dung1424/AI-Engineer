# Bài 06.04 — Đặt framework và MCP vào đúng vai trò

## 1. Hiểu đúng bản chất của 3 tầng công cụ phổ biến ngoài thực tế

Khi đọc tin tức AI, bạn sẽ thấy rất nhiều cái tên như **MCP (Model Context Protocol)**, **LangGraph**, **Temporal**, **CrewAI**. Hiểu xong Bài 01–06 của chặng này, bạn đã nắm trọn gốc rễ để đặt mọi công cụ vào đúng chỗ:

| Công cụ / Chuẩn | Vai trò thật sự của nó là gì? | Điều nó KHÔNG TỰ LÀM THAY BẠN |
| --- | --- | --- |
| **MCP (Model Context Protocol)** | **Giao thức chuẩn hóa** để ứng dụng/client khám phá và gọi tool/resource từ các server bên ngoài theo một định dạng thống nhất (giống chuẩn USB-C cho tool!) | **MCP KHÔNG phải là Agent Planner!** Nó không tự lên kế hoạch suy luận, cũng không tự thay bạn quyết định chính sách phân quyền nghiệp vụ |
| **Framework Durable Execution** (như Temporal, LangGraph checkpointing) | Hỗ trợ lưu checkpoint bền, nối lại workflow sau crash, quản lý retry và chờ duyệt dài ngày | **KHÔNG loại bỏ nhu cầu Idempotency cho effect bên ngoài!** Nếu workflow bị replay sau khi mất ACK từ API email/thanh toán, phía nhận vẫn cần idempotency key để không bị trùng! |

```mermaid
flowchart LR
    PL["Agent Planner (LLM)<br/>Quyết định bước tiếp"] --> WF["Workflow / Durable Runtime<br/>(State, Checkpoint, Retry, Budget)"]
    WF -->|"Gọi qua giao thức chuẩn MCP"| MCP["MCP Server (Tool Provider)<br/>(Cung cấp schema + thực thi tool)"]
    MCP -->|"BẮT BUỘC vẫn cần Idempotency Key!"| EXT["Hệ thống ngoài<br/>(Email, Payment, ERP)"]
```

## 2. Khi nào nên viết tay bằng Python thuần vs khi nào nên đưa Framework vào?

- **Viết gọn bằng Python + FastAPI + SQLite (như project Chặng 6 & Repo 10–12):** Khi luồng của bạn rõ ràng, cần kiểm soát từng dòng lỗi, dễ debug và không muốn phụ thuộc tầng trừu tượng phức tạp.
- **Đưa Durable Framework / MCP vào:** Khi hệ thống phình lớn sang hàng chục dịch vụ dùng chung bộ tool (MCP giúp tái sử dụng tool server giữa nhiều ứng dụng), hoặc cần hàng nghìn workflow chạy treo hàng tuần chờ duyệt trên nhiều worker phân tán.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cấu trúc gói tin chuẩn kiểu `MCP` (`tools/list` và `tools/call`) — thấy ngay MCP chỉ là **lớp giao thức mô tả và gọi công cụ**, hoàn toàn tách biệt với bộ não Planner:

```python
import json

# 1. MCP server chỉ công bố danh sách tool và schema (KHÔNG phải planner!)
mcp_tools_list = {
    "tools": [
        {
            "name": "aggregate_sales",
            "description": "Tính tổng doanh số chính xác bằng Decimal trên snapshot hiện tại.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        }
    ]
}

# 2. Client gửi lời gọi chuẩn hóa kèm idempotency_key cho tác dụng ngoài
mcp_tool_call = {
    "method": "tools/call",
    "params": {"name": "aggregate_sales", "arguments": {}, "idempotency_key": "req-run01-step2"},
}

print("MCP tools/list:", json.dumps(mcp_tools_list, ensure_ascii=False))
print("MCP tools/call:", json.dumps(mcp_tool_call, ensure_ascii=False))
```

## 4. Tự kiểm tra

**06.04A.** MCP có tự là agent planner không?

**06.04B.** Framework durable có loại bỏ nhu cầu idempotency effect ngoài không?

---

**Đáp án ngắn:**

- **06.04A:** **Không.** MCP chỉ là giao thức chuẩn hóa để kết nối, mô tả và gọi tool/resource giữa client và server; nó không tự đóng vai trò bộ lập kế hoạch (planner) của agent.
- **06.04B:** **Không.** Durable framework giúp khôi phục state và replay bước sau crash (*at-least-once*), nhưng khi replay một bước đã chạm ra hệ thống ngoài (như gửi email/thanh toán), bạn vẫn bắt buộc cần idempotency key ở hệ thống ngoài để chống trùng lặp.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/03-connect-a-real-planner.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/01-events-and-audit.md)
