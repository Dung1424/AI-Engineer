# Bài 07.01 — Hàng đợi nền (Job Queues) & Pattern `202 Accepted` cho tác vụ AI nặng

## 1. Tại sao chạy OCR, Whisper hay YOLO trực tiếp trong HTTP Request sẽ làm treo cả server?

Các tác vụ AI nặng (đọc PDF 20 trang, phiên âm cuộc gọi 5 phút, phân tích video MP4, huấn luyện 4 mô hình ML) thường mất **5 giây đến vài phút**. Nếu bạn chạy trực tiếp trong endpoint `POST /analyze`:
1. **HTTP Timeout (504 Gateway Timeout):** Nginx/Cloudflare tự cắt kết nối sau 30–60 giây dù server vẫn đang chạy dở.
2. **Nghẽn toàn bộ Event Loop / Worker:** chỉ cần 4 người bấm phân tích cùng lúc là mọi người dùng khác kể cả bấm xem trang chủ hay `/health` đều bị treo cứng!
3. **Không retry sạch khi crash:** tiến trình bị giết giữa chừng mất sạch trạng thái.

## 2. Kiến trúc chuẩn `202 Accepted` + Hàng đợi Worker

```mermaid
flowchart LR
    UI["Client / Vue UI"] -->|"POST /jobs"| API["FastAPI (Nhận nhanh <50ms)<br/>Lưu job=queued · Trả HTTP 202 + job_id"]
    API --> Q["Job Queue<br/>(SQLite Queue / Redis / Celery)"]
    Q --> W["Worker Subprocess riêng<br/>(OCR · Whisper · YOLO · ML Train)"]
    W -->|"Cập nhật progress % & result"| DB["Store (SQLite / Postgres)"]
    UI -->|"Poll / SSE GET /jobs/{id}"| DB
```

**Vòng đời chuẩn của một Background Job:**
`queued` → `running` (`progress: 0..100%`) → `succeeded` | `failed` (kèm mã lỗi rõ ràng & có thể retry) | `canceled`.

## 3. Thực hành mô phỏng Máy trạng thái Job Queue & Dead-Letter Queue (DLQ) bằng Python

```python
def process_job_attempt(job, fail_until_attempt=2):
    job["attempts"] += 1
    if job["attempts"] <= fail_until_attempt:
        if job["attempts"] >= job["max_retries"]:
            job["status"] = "dead_letter"
        else:
            job["status"] = "retry_scheduled"
    else:
        job["status"] = "succeeded"
    return job["status"]

job = {"id": "job-88", "status": "queued", "attempts": 0, "max_retries": 3}
for step in range(3):
    print(f"Lần thử {step + 1}:", process_job_attempt(job, fail_until_attempt=2))
```

## 4. Liên hệ với các Repo AI

- **Repo 03, 04, 07, 09, 12:** đều tách bước nặng (PaddleOCR, Llama 4 Scout Vision, Whisper ASR, huấn luyện 4 model ML, phân tích video YOLO11) sang **Subprocess / Worker nền** và trả `202 Accepted` ngay lập tức để giao diện luôn mượt!

## 5. Tự kiểm tra

**07.01A.** Vì sao API nhận yêu cầu phân tích video hoặc OCR nên trả về mã HTTP `202 Accepted` kèm `job_id` thay vì đợi chạy xong mới trả `200 OK`?

**07.01B.** Dead-Letter Queue (DLQ) trong hệ thống hàng đợi nền dùng để làm gì?

---

**Đáp án ngắn:**

- **07.01A:** Để không bị timeout kết nối (504), không khóa worker phục vụ các request nhẹ khác, đồng thời cho phép giao diện hiển thị thanh tiến độ và nhận kết quả khi hoàn tất.
- **07.01B:** Lưu riêng những job đã thử lại hết số lần cho phép (`max_retries`) mà vẫn lỗi, tránh làm kẹt hàng đợi chính và giúp kỹ sư điều tra/chạy lại sau.
