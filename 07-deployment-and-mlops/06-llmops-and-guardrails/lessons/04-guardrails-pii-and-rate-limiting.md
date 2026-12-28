# Bài 06.04 — Guardrails đầu vào/đầu ra, Che PII & Rate Limiting theo Token

## 1. Tại sao không bao giờ chỉ dựa vào System Prompt để bảo vệ hệ thống?

Câu nhắc *"Đừng bao giờ tiết lộ dữ liệu mật"* trong System Prompt chỉ là **gợi ý mềm** đối với mô hình xác suất. Hệ thống AI production bắt buộc đặt **2 lớp Guardrails bằng code xác định** bọc lấy LLM:

```mermaid
flowchart LR
    IN["Input User"] --> IG["Input Guardrail<br/>• Rate Limit (Req + Token)<br/>• Giới hạn độ dài<br/>• Quét Injection / Che PII"]
    IG --> LLM["LLM / RAG / Agent"]
    LLM --> OG["Output Guardrail<br/>• Kiểm JSON Schema<br/>• Kiểm Citation ID thật<br/>• Che PII rò rỉ / Chặn từ cấm"]
    OG --> OUT["Phản hồi an toàn"]
```

## 2. Che thông tin nhạy cảm (PII Masking)

Trước khi gửi văn bản ra API bên thứ ba, ghi log hoặc xuất báo cáo cho bộ phận khác, cần che các mẫu dữ liệu định danh cá nhân (PII):
- Số điện thoại Việt Nam (`0901234567` → `090***4567`)
- Số CCCD 12 chữ số (`079201001234` → `079******234`)
- Email, số thẻ ngân hàng, mã token / API key (`sk-...`, `Bearer ...`).

## 3. Rate Limiting theo cả Request lẫn Token Budget

Giới hạn truyền thống `60 request / phút` là **chưa đủ** cho ứng dụng LLM! Một kẻ xấu chỉ cần gửi 10 request mỗi phút nhưng mỗi request dài 40.000 token là đủ đốt sạch hạn mức API (**Wallet Drain Attack**).
- Luôn áp dụng song song:
  1. **RPM (Requests Per Minute)** theo user/IP.
  2. **TPM (Tokens Per Minute / Daily Token Budget)** + khóa cứng `max_input_chars` và `max_output_tokens`.

## 4. Thực hành bộ lọc Che PII & Kiểm soát ngân sách Token bằng Python

```python
import re

def mask_pii(text):
    # Che CCCD 12 số trước, sau đó che SĐT 10 số bắt đầu bằng 0
    text = re.sub(r"\b(\d{3})\d{6}(\d{3})\b", r"\1******\2", text)
    text = re.sub(r"\b(0\d{2})\d{4}(\d{3})\b", r"\1****\2", text)
    text = re.sub(r"([a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]*(@[a-zA-Z0-9.-]+)", r"\1***\2", text)
    return text

def check_token_budget(used_tokens, incoming_tokens, limit=50_000):
    if used_tokens + incoming_tokens > limit:
        return {"allowed": False, "remaining": max(0, limit - used_tokens)}
    return {"allowed": True, "remaining": limit - (used_tokens + incoming_tokens)}

raw = "Khách An, SĐT 0901234567, CCCD 079201001234, email an.nguyen@shop.vn"
print("Sau che PII:", mask_pii(raw))
print("Kiểm ngân sách:", check_token_budget(48_500, 2_000, limit=50_000))
```

## 5. Liên hệ với các Repo AI

- **Repo 07 (`07-call-processing`):** có bộ che PII tự động trước khi xuất báo cáo QA tổng đài.
- **Repo 10 (`10-task-agent`):** quét Prompt Injection ở tầng `TicketGraph + Policy` trước khi để Planner gọi công cụ.

## 6. Tự kiểm tra

**06.04A.** Vì sao Rate Limit chỉ đếm số request/phút (RPM) vẫn dễ bị tấn công đốt tiền API LLM?

**06.04B.** Nêu 3 kiểm tra bắt buộc ở tầng **Output Guardrail** bằng code xác định trước khi trả lời người dùng.

---

**Đáp án ngắn:**

- **06.04A:** Vì kẻ tấn công có thể gửi ít request nhưng mỗi request có độ dài hàng chục nghìn token; cần kết hợp giới hạn **số token (TPM / Daily Budget)** và giới hạn độ dài input/output tối đa.
- **06.04B:** (1) Xác thực đúng **JSON Schema / Pydantic**; (2) Kiểm chứng **Citation ID / số liệu** có tồn tại thật trong nguồn dữ liệu; (3) Quét và **che PII / khóa bí mật** nếu vô tình lọt vào câu trả lời.
