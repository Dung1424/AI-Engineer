# Bài 01.02 — Tool calling: model đề xuất, ứng dụng thực thi

## 1. Phân quyền tuyệt đối: Model chỉ ĐỀ XUẤT — Ứng dụng mới THỰC THI

Một hiểu lầm cực phổ biến là nghĩ rằng khi LLM bật tính năng Function / Tool Calling, bản thân model đang "tự chạy code trên máy bạn". **Thực tế hoàn toàn ngược lại:**

```mermaid
sequenceDiagram
    participant App as Ứng dụng (Python Server)
    participant LLM as Model (LLM)
    participant Handler as Tool Handler
    App->>LLM: Gửi yêu cầu + danh sách schema tool được phép
    LLM-->>App: Trả về JSON ĐỀ XUẤT {"tool": "aggregate_sales", "args": {...}}
    Note over App: Lúc này handler CHƯA HỀ CHẠY!
    App->>App: Kiểm Allowlist + Validate Schema + Kiểm Quyền
    App->>Handler: Ứng dụng gọi hàm thật
    Handler-->>App: Trả về Tool Result (bằng chứng cấu trúc)
    App->>LLM: Gửi Tool Result cho lượt suy luận tiếp
    LLM-->>App: Trả về Final Text cho người dùng
```

## 2. Hai sự thật sống còn trong vòng Tool Calling

1. **Model trả về JSON tool call KHÔNG có nghĩa handler đã chạy!**
   - JSON đó mới chỉ là **một đề xuất văn bản/cấu trúc** (*proposal*). Handler chỉ thực sự chạy sau khi phía ứng dụng kiểm duyệt xong và chủ động gọi nó.
2. **`Tool result` và `Final model text` KHÔNG có cùng mức độ bằng chứng!**
   - **`Tool result`** là kết quả trực tiếp do code Python / cơ sở dữ liệu tính ra (ví dụ `{"total": "91.45"}`) — đây là **bằng chứng có thể kiểm chứng** (*authoritative evidence*).
   - **`Final model text`** là đoạn văn bản do LLM diễn đạt lại sau đó — model vẫn có thể chép nhầm số `91.45` thành `94.15` hoặc tự viết *"đã công bố"* dù chưa có tool publish nào chạy! Vì vậy ứng dụng luôn lưu và kiểm tra dựa trên `tool result` + trạng thái DB, không tin lời diễn đạt của model làm nguồn sự thật.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa rõ 2 tầng: model đề xuất JSON (chưa chạy), ứng dụng chạy handler lấy `tool_result`, rồi so sánh phát hiện nếu `final_model_text` viết lệch số:

```python
proposal = {"tool": "aggregate_sales", "args": {"currency": "USD"}}
handler_executed = False
print("1. Ngay khi model trả proposal -> handler đã chạy chưa?", handler_executed)

# 2. Ứng dụng kiểm duyệt và thực thi handler thật
tool_result = {"total_usd": "91.45", "orders": 6}
handler_executed = True
print("2. Sau khi ứng dụng chạy handler -> tool_result =", tool_result)

# 3. Kiểm chứng final text của model so với bằng chứng từ tool_result
final_model_text = "Tổng doanh số kỳ này là 94.15 USD."  # model chép nhầm!
matches_evidence = tool_result["total_usd"] in final_model_text
print("3. Final text có khớp bằng chứng tool_result không?", matches_evidence)
```

## 4. Tự kiểm tra

**01.02A.** Model trả JSON tool call có nghĩa handler đã chạy chưa?

**01.02B.** Tool result và final model text có phải cùng một mức bằng chứng không?

---

**Đáp án ngắn:**

- **01.02A:** **Chưa.** JSON tool call chỉ là đề xuất của model; handler chỉ chạy khi ứng dụng đã xác thực hợp đồng/quyền và chủ động thực thi nó.
- **01.02B:** **Không.** `Tool result` là đầu ra trực tiếp từ code/dữ liệu thực (bằng chứng đáng tin hơn), còn `final model text` là văn bản diễn giải lại của LLM và vẫn có thể sai số hoặc nói quá sự thật.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/01-functions-as-tools.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/03-workflow-versus-agent.md)
