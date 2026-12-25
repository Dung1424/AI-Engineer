# Chuẩn bị môi trường Chặng 7 — Triển khai Production & MLOps

Trước khi vào bài đầu tiên của Chặng 7, hãy kiểm tra nhanh các công cụ cơ bản trên máy local để bạn có thể tự tay build Docker image, chạy kiểm thử và giả lập triển khai.

## 1. Kiểm tra công cụ trên máy

Chạy lệnh sau trong terminal:

```bash
python3 --version
docker --version
git --version
```

- **Python 3.11+** (có thể dùng lại môi trường ảo `.venv` từ các chặng trước).
- **Docker Desktop** (macOS/Windows) hoặc **Colima / OrbStack / Docker Engine** (Linux) nếu muốn tự `docker build` và `docker run` trên máy.
- Nếu máy chưa cài Docker ngay lập tức, bạn vẫn hoàn toàn học và chạy được toàn bộ ví dụ Python mô phỏng (tính kích thước image, CI Eval Gate, tính chi phí worker/GPU, phát hiện drift) trực tiếp ngay trên trình duyệt bằng nút **Viết & chạy thử**.

## 2. Danh sách kiểm tra đầu vào

- Đã hoàn thành hoặc nắm cơ bản về FastAPI (`Chặng 1/6`), đánh giá mô hình (`Chặng 3–5`) và workflow/agent (`Chặng 6`).
- Biết phân biệt biến môi trường `.env` (không commit) và cấu hình công khai.
- Sẵn sàng tư duy **kỹ sư hệ thống**: không chỉ hỏi *"model có chạy được không?"*, mà hỏi *"chạy tốn bao nhiêu RAM/tiền, lỗi thì phát hiện ra sao và rollback trong bao lâu?"*.

[Tổng quan chặng](../README.md) · [Bắt đầu bài 01.01](../01-packaging-and-docker/lessons/01-multistage-docker.md)
