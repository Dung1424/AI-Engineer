# Bài 08.02 — Chạy index, hỏi CLI và gọi API

## 1. Bộ lệnh thực hành trọn vòng từ thư mục `05-llm-and-rag/`

```bash
# 1. Lập chỉ mục offline cho 8 tài liệu Thư viện Mây
library-rag-index

# 2. Hỏi thử nhanh qua CLI (chế độ offline_extractive mặc định)
library-rag-ask "Phí thẻ thành viên mỗi năm bao nhiêu?"

# 3. Chấm đánh giá tách riêng dev và test
library-rag-evaluate --split dev
library-rag-evaluate --split test

# 4. Chạy bộ kiểm thử tự động
python -m pytest project/tests -q

# 5. (Tùy chọn) Mở API cục bộ tại http://127.0.0.1:8003/docs
python -m uvicorn library_rag.api:app --host 127.0.0.1 --port 8003
```

## 2. Đọc đúng trạng thái `/health` và mã trạng thái lỗi

Khi vận hành dịch vụ RAG có nhiều thành phần phụ thuộc (Index cục bộ + Provider LLM bên ngoài), hãy phân biệt cực rõ 2 điều:

1. **`GET /health` trả `index_ready: true` KHÔNG chứng minh Ollama (LLM) đang hoạt động!**
   - `index_ready: true` chỉ cho biết API đã nạp thành công tệp chỉ mục tài liệu (`chunks + vectorizer + fingerprint`) từ ổ đĩa.
   - Nếu chế độ đang cấu hình gọi Ollama local nhưng bạn chưa bật tiến trình `ollama serve` (hoặc chưa kéo model), `/health` của index vẫn sẵn sàng trong khi lời gọi LLM thật sẽ báo lỗi kết nối! Cần báo tách rõ trạng thái `index_ready` và trạng thái/chế độ của `generator` (`mode`).
2. **Thiếu evidence (`abstained`) và Provider timeout KHÔNG bao giờ dùng chung một trạng thái!**

| Tình huống | Trạng thái đúng | Ý nghĩa với người dùng & kỹ sư vận hành |
| --- | --- | --- |
| Đã tìm trong index, không có đoạn đủ căn cứ | **`abstained` (`HTTP 200`)** | Hệ thống bình thường; kho tài liệu không chứa đáp án |
| Ollama / API LLM quá thời gian chờ hoặc sập | **`provider_timeout` / `provider_error` (`HTTP 503/504`)** | Lỗi kỹ thuật hạ tầng; cần thử lại hoặc kiểm tra server LLM |

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng cấu trúc JSON của `/health` và so sánh phản hồi giữa `abstained` vs `provider_timeout`:

```python
health_response = {
    "status": "ok",
    "index_ready": True,
    "index_fingerprint": "a1b2c3d4e5f6",
    "mode": "offline_extractive",
    "ollama_checked": False,  # index_ready=True KHÔNG tự chứng minh Ollama đang chạy!
}

resp_abstain = {"http": 200, "status": "abstained", "reason": "no_sufficient_evidence"}
resp_timeout = {"http": 504, "status": "provider_timeout", "reason": "llm_request_timed_out"}

print("/health:", health_response)
print("Thiếu evidence:  ", resp_abstain)
print("Provider timeout:", resp_timeout)
```

## 4. Tự kiểm tra

**08.02A.** Health index_ready có chứng minh Ollama đang hoạt động không?

**08.02B.** Thiếu evidence và provider timeout có cùng trạng thái không?

---

**Đáp án ngắn:**

- **08.02A:** **Không.** `index_ready` chỉ xác nhận artifact chỉ mục tài liệu đã được nạp thành công, không kiểm chứng tiến trình Ollama hay model bên ngoài đang chạy.
- **08.02B:** **Không.** Thiếu evidence là kết quả nghiệp vụ hợp lệ (`abstained`), còn provider timeout là lỗi kỹ thuật/hạ tầng (`provider_error` / HTTP 5xx) phải tách riêng rõ ràng.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/01-project-layers.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/03-connect-a-real-local-model.md)
