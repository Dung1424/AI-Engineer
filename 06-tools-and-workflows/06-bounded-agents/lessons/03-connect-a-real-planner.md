# Bài 06.03 — Kết nối planner thật

## 1. Đổi từ `ScriptedPlanner` sang `OllamaToolPlanner` — cái gì ĐỔI và cái gì GIỮ NGUYÊN?

Nhờ kiến trúc tách lớp sạch sẽ, khi bạn gắn một LLM thật (như Ollama cục bộ hỗ trợ tool calling, hoặc Cloudflare/Gemini API):

| Thành phần | Khi chuyển sang `OllamaToolPlanner` thật |
| --- | --- |
| **Ai chọn tool tiếp theo?** | **Thay đổi:** LLM thật đọc prompt + kết quả tool trước để chọn bước tiếp |
| **Allowlist & Quyền `publish`?** | **GIỮ NGUYÊN 100%!** **Ollama planner KHÔNG tự có quyền `publish`!** Mọi ranh giới bảo mật, schema, trusted context, `max_turns`, `max_tool_calls` và bước xác minh cuối đều không đổi một ly! |
| **Cách đánh giá chất lượng?** | Phải đo trực tiếp trên model thật — **test mock pass KHÔNG thay được đánh giá model thật!** |

```mermaid
flowchart LR
    subgraph SAME["Khung bảo vệ CỨNG (Giữ nguyên 100% dù đổi Planner)"]
        AL["Allowlist (KHÔNG có publish)"]
        SC["Schema + Trusted Context"]
        BG["Budget (max_turns, max_tools, deadline)"]
        VF["Final Verification bằng Python"]
    end
    P1["ScriptedPlanner (test cơ chế)"] --> SAME
    P2["OllamaToolPlanner (LLM thật)"] --> SAME
```

## 2. Nhắc lại ranh giới bằng chứng của Mock Test

Bộ test của project dùng `MockTransport` để xác minh `OllamaToolPlanner` đóng gói đúng JSON request, xử lý tốt HTTP 500/timeout và parse đúng `tool_calls`. Điều đó rất cần thiết cho CI, **nhưng hoàn toàn KHÔNG thay thế việc đánh giá model thật**: trên thực tế, một model nhỏ (3B–7B) rất dễ quên gọi tool, truyền sai tên tham số hoặc bị lặp vòng — những lỗi đó chỉ lộ ra khi chạy đánh giá trực tiếp với model thật!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cùng một hàm `run_bounded_loop(planner)` chạy giống hệt nhau cho cả `ScriptedPlanner` lẫn `RealModelAdapter` mà vẫn khóa chặt quyền `publish`:

```python
AGENT_ALLOWLIST = {"validate_snapshot", "aggregate_sales", "save_draft"}


def check_planner_proposal(planner_name: str, tool_name: str) -> str:
    if tool_name not in AGENT_ALLOWLIST:
        return f"[{planner_name}] BỊ CHẶN: '{tool_name}' không nằm trong allowlist (không có quyền publish)!"
    return f"[{planner_name}] CHO PHÉP: '{tool_name}'"


print(check_planner_proposal("ScriptedPlanner", "aggregate_sales"))
print(check_planner_proposal("OllamaToolPlanner", "aggregate_sales"))
print(check_planner_proposal("OllamaToolPlanner", "publish_report"))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`):** Cho phép chuyển mượt giữa chế độ chạy giả lập và chế độ gọi Cloudflare AI thật (`llama-3.1-8b` / `llama-3.3-70b`) trên đúng cùng bộ công cụ, allowlist, kiểm chứng trích dẫn sổ tay và chốt chặn duyệt người dùng.

## 5. Tự kiểm tra

**06.03A.** Ollama planner có tự có quyền publish không?

**06.03B.** Mock pass có thay đánh giá model thật không?

---

**Đáp án ngắn:**

- **06.03A:** **Không.** Dù thay `ScriptedPlanner` bằng `OllamaToolPlanner` thật, nó vẫn bị khóa bởi đúng allowlist không có quyền `publish`; việc công bố vẫn phải qua bước review.
- **06.03B:** **Không.** Mock pass chỉ kiểm chứng hợp đồng giao tiếp HTTP/parse của adapter; muốn biết model thật có chọn đúng tool, truyền đúng tham số và hoàn thành nhiệm vụ không phải chạy đánh giá trên model thật.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/02-budgets-and-final-verification.md) · [Bài tiếp](../../06-bounded-agents/lessons/04-frameworks-and-mcp.md)
