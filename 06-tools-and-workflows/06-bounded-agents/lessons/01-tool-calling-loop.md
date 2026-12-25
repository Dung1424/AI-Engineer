# Bài 06.01 — Một agent loop có thể đọc hết

## 1. Giải phẫu một vòng lặp Agent gọn gàng dưới 40 dòng code

Đừng để các framework hào nhoáng làm bạn nghĩ "Agent" là phép màu. Toàn bộ lõi của một **Bounded Agent** chỉ là một vòng `for` có chặn trần:

```mermaid
flowchart LR
    T["Bắt đầu Turn (turn ≤ max_turns)"] --> PL["1. Planner đề xuất<br/>(Tool calls HOẶC Final text)"]
    PL -->|"Có Tool calls"| EX["2. Ứng dụng kiểm Allowlist + Schema<br/>→ Chạy Handler → Cập nhật Trusted Context"]
    EX -->|"Gửi Tool Result lại cho Planner"| T
    PL -->|"Không gọi tool nữa (model_finished)"| VER["3. Ứng dụng TỰ XÁC MINH mục tiêu cuối<br/>(dựa trên Trusted Context, KHÔNG tin lời model!)"]
```

## 2. Hai ranh giới phân tách phải cực kỳ rõ ràng

1. **`ScriptedPlanner` KHÔNG phải là LLM thật!**
   - Trong `report_flow.agent_demo`, `ScriptedPlanner` là một bộ lập kế hoạch viết sẵn bằng code Python trả ra các đề xuất cố định theo từng lượt.
   - Nó dùng để **học và kiểm thử tự động toàn bộ cơ chế vòng lặp, allowlist, budget, và xác minh cuối** mà không cần bật Ollama hay tốn tiền API — hoàn toàn không phải bằng chứng về khả năng suy luận của LLM thật!
2. **Model KHÔNG ĐƯỢC phép tự gán `context.aggregate` bằng câu trả lời văn bản của nó!**
   - `context.aggregate` (kết quả tính tổng doanh số `91.45 USD`) là trường dữ liệu tin cậy (**Trusted State**) — chỉ có **Python handler thật của `aggregate_sales`** mới được ghi giá trị vào đó sau khi thực thi thành công!
   - Nếu cho phép câu chữ của LLM tự ghi đè vào state, model có thể bịa tổng doanh số mà không cần chạy tool nào cả.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để đọc trọn vẹn một vòng Agent nhỏ chạy với `ScriptedPlanner`, thấy rõ chỉ tool handler mới cập nhật `trusted_state["aggregate"]`:

```python
scripted_turns = [
    {"type": "tool_call", "tool": "aggregate_sales", "args": {}},
    {"type": "final", "text": "Bản nháp xong, tổng doanh số là 91.45 USD."},
]

trusted_state = {"aggregate": None}

for turn_idx, proposal in enumerate(scripted_turns, start=1):
    if proposal["type"] == "tool_call":
        # Chỉ handler Python thật mới được ghi vào trusted_state!
        trusted_state["aggregate"] = {"total_usd": "91.45"}
        print(f"Turn {turn_idx}: Chạy handler '{proposal['tool']}' -> trusted_state = {trusted_state}")
    else:
        print(f"Turn {turn_idx}: Planner dừng (model_finished): '{proposal['text']}'")
        verified = trusted_state["aggregate"] is not None
        print("Kiểm chứng cuối từ trusted_state (không tin lời model):", verified)
```

## 4. Tự kiểm tra

**06.01A.** ScriptedPlanner có là LLM thật không?

**06.01B.** Model được tự gán context.aggregate bằng câu trả lời không?

---

**Đáp án ngắn:**

- **06.01A:** **Không.** `ScriptedPlanner` chỉ là kịch bản viết sẵn bằng code để học và kiểm thử cơ chế vòng lặp tool calling ổn định, không phải LLM thật.
- **06.01B:** **Không.** Chỉ tool handler Python đáng tin cậy sau khi thực thi thật mới được cập nhật `context.aggregate`; văn bản trả lời của model không có quyền ghi vào state tin cậy.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/04-concurrency-and-versions.md) · [Bài tiếp](../../06-bounded-agents/lessons/02-budgets-and-final-verification.md)
