# Bài 06.01 — Model Routing, Multi-Provider Fallback & Circuit Breaker

## 1. Tại sao không nên gọi 1 model đắt tiền duy nhất cho mọi request?

Trong hệ thống thật, không phải mọi câu hỏi đều cần đến model 70B hoặc frontier đắt tiền:
- **~35%–50% lượt gọi** là câu hỏi cấu trúc đơn giản (tra mã đơn `ORD-901`, chào hỏi, chọn nút thao tác) → giải bằng **Code xác định (0 AI call, <5 ms, 0 đồng)**.
- **~40% lượt gọi** là phân loại ý định, tóm tắt ngắn, dịch câu truy vấn → dùng **Model nhỏ nhanh (8B)**, rẻ hơn **15×–20×** và độ trễ dưới 400 ms.
- **~10%–20% lượt gọi** phức tạp (suy luận đa bước, tổng hợp nhiều tài liệu mâu thuẫn) → mới đẩy lên **Model lớn (70B / Frontier)**.

```mermaid
flowchart LR
    REQ["Request người dùng"] --> R{"Model Router"}
    R -->|"Mã đơn / Nút lệnh"| D["Code xác định (0 AI · 3ms)"]
    R -->|"Phân loại / Tóm tắt ngắn"| S["Fast LLM 8B (~$0.15/1M)"]
    R -->|"Suy luận sâu / RAG phức tạp"| L["Strong LLM 70B (~$2–3/1M)"]
    L -->|"Lỗi 429 / Timeout"| FB["Fallback Provider / Chế độ an toàn"]
```

## 2. Multi-Provider Fallback & Circuit Breaker (Cầu dao ngắt mạch)

API của nhà cung cấp LLM bên ngoài **chắc chắn sẽ có lúc chậm, hết quota (`429`) hoặc sập (`502/503`)**.
- **Fallback chuỗi ưu tiên:** `Primary Provider` → `Secondary Provider` → `Deterministic / Offline Fallback` (thông báo gọn hoặc chạy luật cơ bản thay vì trả lỗi 500 trắng màn hình).
- **Circuit Breaker:** nếu Primary lỗi liên tiếp `N` lần (VD: 5 lần trong 30 giây), **mở cầu dao (OPEN)** trong 60 giây — chuyển thẳng toàn bộ lưu lượng sang Secondary ngay lập tức thay vì bắt mọi user chờ timeout 15 giây mới fail! Sau 60 giây chuyển sang **HALF-OPEN** cho 1 request thử nghiệm: thành công thì đóng cầu dao lại.

## 3. Thực hành viết bộ định tuyến Model & Circuit Breaker bằng Python

```python
import re

def route_request(text, primary_healthy=True):
    cleaned = text.strip()
    if re.fullmatch(r"(ORD|MAY)-\d+", cleaned.upper()):
        return {"tier": "deterministic", "model": "none", "cost_units": 0}
    if len(cleaned) <= 80 and "?" not in cleaned[40:]:
        return {
            "tier": "fast_llm",
            "model": "llama-3.1-8b" if primary_healthy else "backup-8b",
            "cost_units": 1,
        }
    return {
        "tier": "strong_llm",
        "model": "llama-3.3-70b" if primary_healthy else "backup-strong",
        "cost_units": 12,
    }

samples = [
    "ORD-901",
    "Tóm tắt ngắn đơn hàng này giúp mình",
    "So sánh chi tiết điều khoản hoàn tiền quốc tế giữa gói Enterprise 2025 và 2026 và kiểm tra ngoại lệ thuế VAT?",
]
for s in samples:
    print(s[:35].ljust(36), "->", route_request(s))
```

## 4. Liên hệ với các Repo AI

- **Repo 01 (`01-customer-support-chatbot`):** mã đơn `MAY-1003` hoặc phiên đang có nhân viên hỗ trợ gọi **0 lần AI**; chỉ câu tự do mới gọi phân loại ý định tối đa 1 lần.
- **Repo 03, 09, 11, 12:** đều cài sẵn **Fallback xác định / offline** khi Cloudflare Workers AI chưa đặt token hoặc chạm giới hạn quota `4006`.

## 5. Tự kiểm tra

**06.01A.** Circuit Breaker khác gì với việc chỉ cài `retry 3 lần` khi API nhà cung cấp LLM bị sập?

**06.01B.** Nêu 3 tầng phân luồng (tier) trong Model Routing để giảm chi phí mà vẫn giữ chất lượng cao ở ca khó.

---

**Đáp án ngắn:**

- **06.01A:** Nếu chỉ retry, mỗi request mới vẫn tiếp tục gửi sang nhà cung cấp đang chết và bắt user chờ hết timeout mới chuyển hướng. **Circuit Breaker** tự ngắt mạch tạm thời sau nhiều lỗi liên tiếp để chuyển thẳng sang nguồn dự phòng ngay trong vài mili-giây.
- **06.01B:** (1) Code xác định (`0 AI call`) cho các thao tác chuẩn hóa/mã đơn; (2) Model nhỏ nhanh (`8B`) cho tác vụ trung bình; (3) Model mạnh (`70B/Frontier`) chỉ cho ca suy luận phức tạp.
