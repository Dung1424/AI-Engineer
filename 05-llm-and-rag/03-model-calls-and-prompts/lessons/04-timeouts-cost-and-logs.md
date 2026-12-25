# Bài 03.04 — Timeout, retry, thời gian và chi phí

## 1. Tách rạch ròi: Lỗi hệ thống (Provider Timeout) ≠ "Không có đáp án trong tài liệu"

Đây là lỗi thiết kế UX và vận hành rất hay gặp ở các hệ thống RAG:

- Khi nhà cung cấp LLM bị **timeout** (quá thời gian chờ), lỗi mạng hay trả về HTTP 503, một số ứng dụng bắt `except Exception:` rồi âm thầm trả về *"Xin lỗi, tài liệu không có thông tin về câu hỏi này"*!
- **Điều đó là SAI hoàn toàn!**
  - **"Thiếu evidence / Abstain"** nghĩa là hệ thống đã chạy xong bình thường và xác nhận kho tài liệu không chứa thông tin.
  - **"Provider timeout / unavailable"** là **lỗi kỹ thuật tạm thời** — phải trả mã trạng thái lỗi rõ ràng (ví dụ HTTP `502/503/504` hoặc trạng thái `provider_error`), có retry hợp lý với backoff (chỉ cho lỗi tạm thời) và ghi log để kỹ sư trực ca biết đường xử lý!

```mermaid
flowchart LR
    CALL["Gọi LLM Provider"] -->|"Hết giờ / HTTP 503"| ERR["Trạng thái: provider_error (503/504)<br/>Retry có giới hạn + ghi log latency"]
    CALL -->|"Trả lời hợp lệ & thiếu bằng chứng"| ABS["Trạng thái: abstained (200)<br/>Nói rõ tài liệu không nêu thông tin"]
    CALL -->|"Trả lời hợp lệ & đủ nguồn"| OK["Trạng thái: answered (200)<br/>Kèm citations & model_version"]
```

## 2. Ước lượng chi phí Token minh họa (Input vs Output)

Các nhà cung cấp LLM thường tính phí riêng theo **1 triệu token đầu vào** ($a$) và **1 triệu token đầu ra** ($b$):

$$\text{Cost} = \frac{\text{input\_tokens}}{10^6} \cdot a + \frac{\text{output\_tokens}}{10^6} \cdot b$$

Ví dụ: với $a = b = 1$ đơn vị / 1 triệu token, một lượt gọi gửi `1,000` input tokens và nhận `200` output tokens:

$$\text{Cost} = \frac{1000}{1{,}000{,}000} \cdot 1 + \frac{200}{1{,}000{,}000} \cdot 1 = 0.001 + 0.0002 = \mathbf{0.0012} \text{ don vi}$$

(Tức `1,200` token tổng chia cho `1,000,000` = `0.0012` đơn vị — và nhân lên `100,000` lượt/tháng sẽ thành `120` đơn vị!).

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự tính chi phí cho ví dụ trên và quan sát log chuẩn cho một lời gọi LLM (luôn có `latency_ms`, `status`, `input_tokens`, `output_tokens`):

```python
def estimate_cost(input_tokens: int, output_tokens: int, price_in_per_1m: float, price_out_per_1m: float) -> float:
    return (input_tokens / 1_000_000) * price_in_per_1m + (output_tokens / 1_000_000) * price_out_per_1m


cost = estimate_cost(input_tokens=1000, output_tokens=200, price_in_per_1m=1.0, price_out_per_1m=1.0)
print(f"Chi phí 1 lượt gọi (1000 in, 200 out, a=b=1/1M): {cost:.6f} đơn vị")
print(f"Nếu chạy 100,000 lượt gọi tương tự:              {cost * 100_000:.2f} đơn vị")

# Ví dụ bản ghi log vận hành chuẩn (không log bí mật/API key)
call_log = {
    "status": "provider_timeout",
    "latency_ms": 15002,
    "retries": 2,
    "abstained": None,  # KHÔNG đánh nhầm thành abstained=True!
}
print("Log lỗi provider đúng chuẩn:", call_log)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 11 (`projects/11-voice-support-agent`):** Trong tổng đài thoại, độ trễ là sống còn — mỗi lượt hội thoại đều đo tách bạch `STT ms`, `LLM+Tool ms`, `TTS đầu ms` và tổng độ trễ, giúp xác định ngay nút thắt nằm ở bước nghe, bước suy luận hay bước đọc giọng nói.

## 5. Tự kiểm tra

**03.04A.** Provider timeout có nên báo không có đáp án trong tài liệu không?

**03.04B.** a=b=1 đơn vị/triệu token, input 1000/output 200 có phí minh họa nào?

---

**Đáp án ngắn:**

- **03.04A:** **Không.** Provider timeout là lỗi kỹ thuật/hệ thống tạm thời, hoàn toàn khác với việc kho tài liệu không chứa đáp án; phải báo rõ trạng thái lỗi provider (để người dùng thử lại và hệ thống ghi nhận sự cố).
- **03.04B:** $\frac{1000}{10^6}\cdot 1 + \frac{200}{10^6}\cdot 1 = \mathbf{0.0012}$ đơn vị.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/03-json-schema-and-citations.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/01-tfidf-as-a-baseline.md)
