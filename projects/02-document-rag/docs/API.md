# API của repo 02

Gốc API là `http://127.0.0.1:8011`. Mở [OpenAPI](http://127.0.0.1:8011/api/docs) để xem schema thực tế khi app đang chạy. Frontend gọi đường dẫn `/api` cùng origin; Vite proxy sang backend trong bản local.

## Endpoint

| Method | Đường dẫn | Công việc |
| --- | --- | --- |
| GET | `/api/health/live` | Process đang nhận request |
| GET | `/api/health/ready` | Kiểm tra DB của app |
| GET | `/api/v1/system` | Cấu hình, giới hạn, trạng thái provider |
| GET | `/api/v1/workspace` | Số tài liệu/chunk, revision và trạng thái index |
| GET | `/api/v1/documents` | Danh sách tài liệu trong phiên |
| POST | `/api/v1/documents/upload` | Multipart với trường `file`, trả 201 và `duplicate` |
| GET | `/api/v1/documents/{document_id}` | Metadata, pages và chunk canonical |
| DELETE | `/api/v1/documents/{document_id}` | Xóa nguồn và lịch sử liên quan, tăng revision; 204 |
| POST | `/api/v1/samples` | Nạp tám tài liệu mẫu, nội dung trùng được giữ nguyên |
| POST | `/api/v1/indexes` | Lập snapshot chỉ mục cho kho của phiên |
| POST | `/api/v1/search` | Chỉ retrieval/context; không gọi bộ sinh, không lưu lượt hỏi |
| POST | `/api/v1/questions` | Retrieval, sinh/trích đoạn, kiểm citation và lưu kết quả |
| GET | `/api/v1/questions?limit=20&offset=0` | Lịch sử phân trang, limit tối đa 50 |
| GET | `/api/v1/questions/{question_id}` | Tham số, trạng thái và kết quả; có cờ `outdated` |
| DELETE | `/api/v1/questions/{question_id}` | Xóa một lượt hỏi; 204 |

Cookie `rag_session` được cấp tự động; client ngoài trình duyệt phải giữ cookie giữa các request. API không nhận `owner_id` từ payload. Hai client không dùng cùng cookie sẽ có hai kho khác nhau; file DB có dữ liệu không có nghĩa mọi client nhìn thấy cùng kho.

## Lập chỉ mục và hỏi

Payload lập chỉ mục:

```json
{"backend": "tfidf"}
```

Giá trị còn lại là `sentence_transformers`, yêu cầu chuẩn bị model theo [MODEL_SETUP.md](MODEL_SETUP.md).

Payload hỏi sau khi đã lập chỉ mục:

```json
{
  "question": "Thư viện mở cửa thứ Bảy lúc mấy giờ?",
  "document_ids": [],
  "top_k": 3,
  "min_score": 0.18,
  "mode": "extractive",
  "request_id": "example-question-001"
}
```

`question` có 3–2.000 ký tự sau khi bỏ khoảng trắng hai đầu. `top_k` từ 1–8; `min_score` hữu hạn từ 0–1. `document_ids` có tối đa 40 ID duy nhất. **Trong API, mảng rỗng nghĩa là tìm trên toàn bộ kho của phiên.** UI chặn gửi nếu không chọn tài liệu nào, để tránh hiểu nhầm là không dùng nguồn. ID không thuộc phiên trả 404.

`mode` là `extractive` hoặc `ollama`. `request_id` dài 8–80 ký tự, dùng chữ/số/`_`/`-`; frontend sinh ID cho mỗi lượt mới và giữ ID khi retry. Key của lượt hoàn tất chỉ replay nếu nội dung, tham số và index còn khớp; đổi chúng cần key mới. Lượt lỗi có thể retry cùng key khi index không đổi.

`POST /search` dùng cùng các tham số retrieval, bỏ `mode` và `request_id`.

## Đọc response hỏi đáp

| Trường | Cách hiểu |
| --- | --- |
| `id`, `created_at`, `completed_at` | ID và thời gian UTC của lượt hỏi |
| `answer`, `abstained` | Nội dung hoặc thông báo chưa đủ thông tin |
| `retrieval_backend`, `mode` | Bộ tạo vector và bộ sinh được dùng thực tế |
| `index_id`, `corpus_revision` | Snapshot làm cơ sở trả lời |
| `retrieved` | Các hit đã xếp hạng, gồm score và quote nguồn |
| `context_ids` | ID các chunk thực sự được đưa vào context |
| `citations` | Nguồn đã dùng, bắt buộc thuộc context |
| `parameters` | Tham số gốc để xem lại/thử lại |
| `trace`, `duration_ms` | Các công đoạn và thời gian quan sát của lượt này |
| `replayed` | `true` khi server trả kết quả hoàn tất đã lưu cho cùng key |

Mỗi evidence chứa `chunk_id`, `document_id`, `document_title`, `document_sha256`, `page`, `start`, `end`, `quote`, `score`. `start:end` là khoảng nửa mở trên text canonical của trang: lấy text từ start, dừng trước end. `document_sha256` là hash bytes file gốc, không phải hash riêng quote. UI không render HTML từ tài liệu hay câu trả lời.

## Lỗi

Lỗi nghiệp vụ có dạng:

```json
{
  "error": {
    "code": "index_stale",
    "message": "Tài liệu đã thay đổi. Cập nhật chỉ mục trước khi hỏi.",
    "request_id": "http-request-id"
  }
}
```

`request_id` trong lỗi/header phục vụ truy vết HTTP, khác key chống trùng của lượt hỏi trong payload. Log ghi metadata và loại lỗi, không ghi nguyên body câu hỏi/tài liệu.

| HTTP | Nhóm tình huống |
| --- | --- |
| 403 | Origin của request ghi không được phép |
| 404 | Tài nguyên không có hoặc không thuộc phiên |
| 409 | Index thiếu/cũ, kho thay đổi, lượt đang chạy, key khác payload/index, attempt hết hiệu lực |
| 413 | Body HTTP vượt giới hạn |
| 422 | Schema, file/encoding/PDF/văn bản hoặc giới hạn kho không hợp lệ |
| 502 | Model trả output/schema/citation không hợp lệ |
| 503 | Model/provider chưa được cấu hình, chuẩn bị hoặc không phản hồi |
| 500 | Lỗi xử lý khác; trả thông báo an toàn |

Xóa tài liệu/lượt hỏi là xóa cứng trong bản local, chưa có thùng rác. Nút UI có bước xác nhận; việc giữ bản sao DB/khôi phục ngoài ứng dụng do người vận hành quyết định.
