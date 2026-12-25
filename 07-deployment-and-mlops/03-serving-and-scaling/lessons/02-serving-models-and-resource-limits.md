# Bài 03.02 — Phục vụ Model (ONNX / vLLM), Giới hạn RAM/VRAM & Timeout

## 1. Chọn đúng Runtime phục vụ cho từng loại mô hình

| Loại mô hình | Runtime Production chuẩn | Vì sao hơn chạy script thường? |
| --- | --- | --- |
| **Classical ML** (`scikit-learn` / LightGBM) | FastAPI + `joblib` / `ONNX` (nạp 1 lần lúc `lifespan`) | Độ trễ `< 5ms`, tốn ít RAM |
| **Computer Vision / Embedding nhỏ** | **ONNX Runtime** (hoặc TensorRT trên GPU NVIDIA) | Gọn hơn PyTorch full gấp 8–10 lần, tăng tốc 2–4× trên CPU/Edge (xem Repo 12) |
| **Open-Weight LLM (7B–70B)** | **vLLM** / **SGLang** / **TGI** (thay cho Ollama ở traffic lớn) | Hỗ trợ **PagedAttention** & **Continuous Batching**, tăng thông lượng đồng thời 10–20× |

## 2. Đặt 3 lớp rào chắn tài nguyên để tránh sập dây chuyền

1. **Giới hạn kích thước đầu vào:** Giới hạn `max_upload_bytes` (ảnh/video), `max_chars` câu hỏi, `max_output_tokens` để chặn tấn công làm phình RAM/hóa đơn.
2. **Giới hạn đồng thời (`Semaphore` / Queue):** Nếu GPU hoặc CPU chỉ xử lý mượt 4 frame/video cùng lúc, hãy giới hạn `concurrency = 4` và trả `429 Too Many Requests` (hoặc đưa vào hàng đợi nền) thay vì nhận 50 request cùng lúc rồi sập sạch cả server!
3. **Timeout phân tầng rõ ràng:** Timeout kết nối (`connect=3s`), timeout đọc từng chặng LLM (`read=15s`), và tổng ngân sách deadline cho cả workflow (`deadline=30s`).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa bộ kiểm tra ngân sách tải và giới hạn `concurrency` đơn giản bảo vệ server:

```python
MAX_CONCURRENT_JOBS = 2
active_jobs = 0


def accept_video_job(file_mb: float) -> tuple[int, str]:
    global active_jobs
    if file_mb > 50.0:
        return 413, "Tệp vượt giới hạn 50 MB."
    if active_jobs >= MAX_CONCURRENT_JOBS:
        return 429, "Hệ thống đang bận xử lý tối đa luồng; vui lòng thử lại sau."
    active_jobs += 1
    return 202, f"Đã nhận job (đang chạy {active_jobs}/{MAX_CONCURRENT_JOBS})."


for size in [12.0, 25.0, 18.0, 80.0]:
    print(f"Upload {size:4.1f} MB ->", accept_video_job(size))
```

## 4. Tự kiểm tra

**03.02A.** Vì sao ở môi trường Production có nhiều người dùng đồng thời, người ta ưu tiên `vLLM` thay vì chỉ dùng `Ollama` mặc định?

**03.02B.** Đặt giới hạn số job đồng thời (`concurrency limit` + trả `429`) có tác dụng gì khi lưu lượng tăng đột biến?

---

**Đáp án ngắn:**

- **03.02A:** Vì `vLLM` hỗ trợ **PagedAttention** (quản lý KV-Cache không phân mảnh) và **Continuous Batching**, giúp phục vụ đồng thời nhiều người dùng với thông lượng cao hơn rất nhiều.
- **03.02B:** Bảo vệ server khỏi sập dây chuyền / tràn RAM-VRAM (backpressure): giữ các request đang chạy hoàn thành ổn định thay vì làm tất cả cùng chết.

[Mục lục phần](../README.md) · [Bài trước](../../03-serving-and-scaling/lessons/01-fastapi-workers-and-streaming.md) · [Bài tiếp](../../03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md)
