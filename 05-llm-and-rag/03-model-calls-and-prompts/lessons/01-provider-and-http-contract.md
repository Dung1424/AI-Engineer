# Bài 03.01 — Gọi model qua HTTP và adapter

## 1. Tại sao phải bọc LLM sau một lớp Adapter riêng?

Khi xây ứng dụng thực tế, hôm nay bạn có thể gọi **Ollama chạy cục bộ**, tuần sau chuyển sang **Cloudflare Workers AI** hoặc **Gemini API**. Nếu rải `requests.post(...)` và parse JSON thô của riêng một nhà cung cấp khắp mọi nơi trong code, mỗi lần đổi model bạn sẽ phải sửa hàng chục file!

Giải pháp sạch là thiết kế một **Provider Adapter** có giao ước cố định:

```mermaid
flowchart LR
    APP["Logic ứng dụng RAG"] -->|"generate(messages, schema)"| ADP["LLM Adapter<br/>(Timeout, Retry, Parse JSON, Chuẩn hóa lỗi)"]
    ADP -->|"HTTP POST /api/chat"| OLL["Ollama Local"]
    ADP -->|"HTTP POST /ai/run"| CF["Cloudflare / Cloud LLM"]
    ADP -.->|"MockTransport (Unit Test)"| MOCK["Bài test hợp đồng nhanh"]
```

## 2. Hai ranh giới bạn KHÔNG bao giờ được đánh đồng

1. **`HTTP 200` KHÔNG đủ xác nhận JSON nghiệp vụ đúng!**
   - `HTTP 200` chỉ có nghĩa server trả lời xong gói tin mạng.
   - Bên trong nội dung `content`, model vẫn có thể trả về văn bản thường thay vì JSON, thiếu trường bắt buộc (`citations`), sai kiểu dữ liệu, hoặc bọc trong dấu ```` ```json ```` làm vỡ parser! Do đó **sau khi nhận `HTTP 200`, luôn phải có bước parse + validate schema bằng code (Pydantic)**.
2. **Test bằng `MockTransport` pass KHÔNG có nghĩa bạn đã đo chất lượng LLM thật!**
   - Unit test dùng HTTP giả (mock) cực kỳ hữu ích để kiểm tra code adapter xử lý timeout, HTTP 500, hay parse đúng cấu trúc JSON.
   - Nhưng mock chỉ trả lại chuỗi mẫu **do chính bạn viết sẵn** — nó hoàn toàn chưa kiểm tra xem model thật (Llama, Qwen, Gemini) có tuân thủ prompt, tránh ảo giác hay trả lời đúng trên dữ liệu thực tế hay không!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa một hàm kiểm tra hợp đồng phản hồi sau khi nhận `HTTP 200` (tách biệt hẳn lỗi mạng, lỗi parse JSON và lỗi thiếu trường nghiệp vụ):

```python
import json


def parse_llm_response(http_status: int, raw_content: str) -> tuple[bool, str]:
    if http_status != 200:
        return False, f"Lỗi HTTP provider: {http_status}"
    try:
        data = json.loads(raw_content)
    except json.JSONDecodeError:
        return False, "HTTP 200 nhưng content KHÔNG phải JSON hợp lệ!"
    required = {"answer", "citations", "abstained"}
    missing = required - set(data.keys())
    if missing:
        return False, f"HTTP 200 + JSON hợp lệ nhưng THIẾU trường nghiệp vụ: {sorted(missing)}"
    return True, "Hợp lệ cả tầng HTTP lẫn schema nghiệp vụ."


cases = [
    (200, "Phí thẻ là 120.000đ nhé!"),
    (200, '{"answer": "120.000đ"}'),
    (200, '{"answer": "120.000đ", "citations": ["doc_fee#0"], "abstained": false}'),
]
for status, body in cases:
    ok, msg = parse_llm_response(status, body)
    print(f"ok={str(ok):5s} | {msg}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Cả hai Repo đều tách rõ adapter gọi Cloudflare AI / Ollama với lớp chạy chế độ mẫu (mock/offline), đồng thời ghi rõ trong UI/API `mode` nào đang thực sự chạy để không bao giờ đánh lừa người kiểm thử.

## 5. Tự kiểm tra

**03.01A.** HTTP 200 có đủ xác nhận JSON nghiệp vụ đúng không?

**03.01B.** Mock pass có nghĩa đã đo LLM thật không?

---

**Đáp án ngắn:**

- **03.01A:** **Không.** `HTTP 200` chỉ báo giao tiếp mạng thành công; nội dung model trả về vẫn có thể sai cú pháp JSON, thiếu trường hoặc sai kiểu dữ liệu nên phải validate schema riêng bằng code.
- **03.01B:** **Không.** Mock test chỉ kiểm tra hợp đồng kỹ thuật của adapter (gửi request, xử lý lỗi/timeout, parse JSON); muốn biết chất lượng thật của LLM phải chạy đánh giá trên model thật.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/04-decoding-and-memory.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/02-prompts-and-instruction-data.md)
