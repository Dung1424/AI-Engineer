# Bài 01.01 — Dockerfile đa tầng (Multi-stage) cho dịch vụ Python AI

## 1. Tại sao dịch vụ AI hay bị ảnh Docker nặng tới 4–8 GB?

Khi đóng gói ứng dụng FastAPI + ML/DL bằng một `Dockerfile` đơn giản kiểu `FROM python:3.11`, bạn vô tình gói cả:
- Bộ biên dịch C/C++ (`gcc`, `build-essential`) chỉ cần lúc cài thư viện,
- Bộ đệm tải về (`pip cache`),
- Toàn bộ file rác (`tests/`, `outputs/`, `.git/`, `.venv/`, video/ảnh mẫu nặng hàng trăm MB) vì quên `.dockerignore`!

**Multi-stage Dockerfile** tách quá trình đóng gói thành **2 giai đoạn độc lập**:

```mermaid
flowchart LR
    S1["Giai đoạn 1: Builder<br/>(python:3.11-slim + gcc + pip wheel)<br/>Biên dịch & cài gói vào /opt/venv"] -->|"CHỈ copy /opt/venv + src/"| S2["Giai đoạn 2: Runtime<br/>(python:3.11-slim sạch, 0 gcc, 0 cache)<br/>Giảm 60–75% dung lượng Image!"]
```

> **Kéo thử trực tiếp ở Phòng thí nghiệm Triển khai & MLOps bên trên:** mở tab **Docker & Image Size**, bật/tắt **Multi-stage**, **`.dockerignore`** và **ONNX thay PyTorch full** để thấy dung lượng image tụt từ `3,800 MB` xuống còn dưới `320 MB`!

## 2. Thứ tự dòng `COPY` quyết định tốc độ build (Layer Caching)

Docker cache từng dòng lệnh từ trên xuống dưới. Nếu bạn viết `COPY . .` *trước* `pip install -r requirements.txt`, chỉ cần sửa 1 dấu chấm trong code là Docker phải tải và cài lại toàn bộ thư viện mất 5 phút!

**Thứ tự vàng bắt buộc:**
1. `COPY pyproject.toml requirements.txt ./`
2. `RUN pip install --no-cache-dir -r requirements.txt` (tầng này được cache 99% số lần build!)
3. `COPY src/ ./src/` (chỉ chạy lại mất 0.5 giây khi sửa code!)

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng bộ kiểm tra tĩnh cho một `Dockerfile` AI (kiểm tra đủ Multi-stage, `--no-cache-dir` và thứ tự copy dependency trước source code):

```python
dockerfile_sample = """
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY src/ ./src/
ENV PATH="/opt/venv/bin:$PATH"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""

checks = {
    "has_multistage": dockerfile_sample.count("FROM ") >= 2,
    "copies_requirements_first": dockerfile_sample.find("requirements.txt") < dockerfile_sample.find("COPY src/"),
    "disables_pip_cache": "--no-cache-dir" in dockerfile_sample,
}
for name, ok in checks.items():
    print(f"[{'ĐẠT' if ok else 'THIẾU'}] {name}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Nếu chỉ chạy nhận diện khuôn mặt & cảm xúc bằng **ONNX Runtime** thay vì đóng gói cả PyTorch + CUDA toolkit (nặng >3 GB), image nhẹ gọn gấp 8–10 lần và khởi động (cold start) trên Cloud Run chỉ mất vài giây!

## 5. Tự kiểm tra

**01.01A.** Vì sao nên `COPY requirements.txt` và `pip install` trước khi `COPY src/` trong Dockerfile?

**01.01B.** Multi-stage build giúp loại bỏ thành phần nào khỏi image chạy thật (runtime)?

---

**Đáp án ngắn:**

- **01.01A:** Để tận dụng **Docker Layer Caching** — khi bạn chỉ sửa mã nguồn trong `src/`, tầng cài đặt thư viện phía trên được dùng lại từ cache thay vì tải và cài lại từ đầu mỗi lần build.
- **01.01B:** Loại bỏ các công cụ chỉ cần lúc biên dịch (như `gcc`, `build-essential`), file tạm và cache build, chỉ giữ lại môi trường chạy sạch (`.venv` / wheels) và mã nguồn cần thiết.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-packaging-and-docker/lessons/02-secrets-and-reproducibility.md)
