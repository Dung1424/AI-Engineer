# Bài 06.02 — Prompt Caching, Exact Cache & Semantic Cache

## 1. Ba lớp Cache giúp giảm 50%–85% hóa đơn LLM và hạ mạnh TTFT

Một ứng dụng AI thực tế luôn có rất nhiều phần lặp lại — từ System Prompt 2.000 token giống hệt nhau ở mọi request cho tới hàng trăm khách cùng hỏi *"Chính sách đổi trả bao nhiêu ngày?"*.

| Lớp Cache | Cache cái gì? | Tiết kiệm gì? | Rủi ro cần tránh |
| --- | --- | --- | --- |
| **1. Provider Prompt Cache** (Prefix Cache) | Phần **đầu prompt tĩnh** (System Prompt, định nghĩa Tools, tài liệu chung) | Giảm 50%–90% giá input token & cắt mạnh **TTFT** | Đặt biến động (như `timestamp`, `user_id`) lên đầu prompt sẽ **phá vỡ toàn bộ prefix cache**! |
| **2. Exact Cache** (SQLite / Redis) | Khóa hash `(model, prompt_version, normalized_input)` → câu trả lời đã tính | **0 đồng**, trả về trong `< 5 ms` | Quên gắn `prompt_version` hoặc `index_version` vào key khiến trả kết quả cũ sau khi cập nhật |
| **3. Semantic Cache** (Vector) | Embedding câu hỏi có độ tương đồng Cosine `≥ 0.96` với câu đã hỏi trước | Bắt được câu hỏi đồng nghĩa (*"đổi hàng mấy ngày?"* ≈ *"hạn đổi trả?"*) | Đặt ngưỡng quá thấp (`< 0.92`) dễ **trả nhầm câu trả lời** giữa 2 câu khác nghĩa tinh tế (VD: *"đơn #101"* vs *"đơn #102"*)! |

## 2. Quy tắc vàng để KHÔNG phá Prompt Caching

Luôn sắp xếp prompt theo thứ tự **Tĩnh ở trên → Động ở dưới**:
1. `[TĨNH 100%]` System Instructions + Định nghĩa JSON Schema / Tools
2. `[TĨNH THEO PHIÊN]` Tài liệu ngữ cảnh cố định
3. `[ĐỘNG]` Lịch sử hội thoại gần nhất + Câu hỏi hiện tại của user (kèm `user_id`, ngày giờ)

## 3. Thực hành xây Exact Cache có phiên bản & TTL bằng Python

```python
import hashlib

class VersionedAiCache:
    def __init__(self, prompt_version="v1", index_version="idx-1"):
        self.prompt_version = prompt_version
        self.index_version = index_version
        self.store = {}

    def make_key(self, text, role="public"):
        norm = " ".join(text.lower().split())
        raw = f"{self.prompt_version}|{self.index_version}|{role}|{norm}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def get(self, text, role="public"):
        return self.store.get(self.make_key(text, role))

    def put(self, text, value, role="public"):
        self.store[self.make_key(text, role)] = value

cache = VersionedAiCache(prompt_version="v2", index_version="idx-5")
cache.put("  Hạn đổi trả  bao lâu? ", "7 ngày kể từ khi nhận hàng.", role="customer")

print("Tra lại khác khoảng trắng:", cache.get("hạn đổi trả bao lâu?", role="customer"))
print("Tra sai quyền (isolation):", cache.get("hạn đổi trả bao lâu?", role="admin"))
```

## 4. Liên hệ với các Repo AI

- **Repo 08 (`08-csv-reporting`):** bước **Batch AI Enrichment** phân loại cột văn bản tự do dùng **SQLite Cache** — nếu file Excel 5.000 dòng chỉ có 120 giá trị văn bản khác nhau, hệ thống chỉ gọi AI đúng 120 lần thay vì 5.000 lần!

## 5. Tự kiểm tra

**06.02A.** Vì sao tuyệt đối không được đưa `thời gian hiện tại (timestamp)` lên dòng đầu tiên của System Prompt khi muốn dùng Prompt Caching?

**06.02B.** Vì sao khóa cache trong hệ thống RAG/CSKH bắt buộc phải chứa cả `role / tenant_id` và `index_version`?

---

**Đáp án ngắn:**

- **06.02A:** Vì Prompt/Prefix Caching chỉ khớp từ ký tự đầu tiên cho tới vị trí khác biệt đầu tiên; đặt `timestamp` ở đầu làm mỗi giây đều lệch prefix nên tỷ lệ trúng cache bằng `0%`.
- **06.02B:** Chứa `role / tenant_id` để chống **rò rỉ dữ liệu giữa các phòng ban/người dùng**; chứa `index_version` để tự động làm mới cache khi tài liệu gốc vừa cập nhật.
