# Bài 01.02 — Khóa phiên bản, `.env` và Quản lý Secrets an toàn

## 1. Bốn sai lầm bảo mật gây lộ API Key phổ biến nhất ở dự án AI

Rất nhiều khóa API (OpenAI, Gemini, Cloudflare AI, LiveKit) bị lộ lên GitHub chỉ trong vòng vài phút vì 4 lỗi sau:

| Sai lầm | Hậu quả thực tế | Cách làm chuẩn Production |
| --- | --- | --- |
| Commit thẳng `.env` lên Git | Bot quét GitHub đánh cắp key trong < 60 giây, đốt hết hạn mức thanh toán | Chỉ commit `.env.example` (giá trị rỗng); thêm `.env` vào `.gitignore` |
| Ghi `ENV API_KEY=sk-...` trong `Dockerfile` | Bất kỳ ai chạy `docker history` / `docker inspect` đều đọc trần key | Tiêm biến môi trường lúc **runtime** (`docker run -e` / Secret Manager) |
| Để lộ key trong mã nguồn Frontend (`VITE_API_KEY`) | Mọi trình duyệt mở DevTools đều thấy trọn khóa bí mật | Mọi lời gọi LLM/Cloud API đều phải đi qua **Backend Proxy** (như Repo 10–11) |
| In nguyên biến môi trường / header ra log lỗi | Lộ key trong hệ thống tập trung log (Datadog / Cloud Logging) | Luôn che mặt nạ (*redact*) trước khi ghi log |

## 2. Khóa phiên bản (Lockfile) để tránh "Hôm qua chạy ngon, hôm nay sập"

Trong `requirements.txt`, viết `fastapi` hoặc `scikit-learn` (không khóa phiên bản) là **quả bom nổ chậm**:
- Máy train cài `scikit-learn==1.5.2`, 2 tháng sau Docker build tải bản `1.6.0` mới hơn → nạp file `.joblib` cũ bị cảnh báo hoặc lệch dự đoán!
- **Chuẩn sản xuất:** Dùng tệp khóa phiên bản chính xác (`uv.lock`, `poetry.lock`, hoặc `requirements.txt` gắn `==`) và lưu kèm `python_version` + `model_version` trong metadata.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây viết một hàm kiểm tra cấu hình khởi động bắt buộc (Fail-fast) và che giấu bí mật an toàn khi in log:

```python
import os


def redact_secret(value: str) -> str:
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"


def validate_runtime_env(env: dict[str, str], required_keys: list[str]) -> dict[str, str]:
    missing = [k for k in required_keys if not env.get(k, "").strip()]
    if missing:
        raise RuntimeError(f"THIẾU BIẾN MÔI TRƯỜNG BẮT BUỘC: {missing} (Fail-fast lúc startup!)")
    return {k: redact_secret(env[k]) for k in required_keys}


fake_env = {"CLOUDFLARE_API_TOKEN": "cf_live_9876543210abcdef", "APP_ENV": "production"}
print("Log khởi động an toàn:", validate_runtime_env(fake_env, ["CLOUDFLARE_API_TOKEN", "APP_ENV"]))
```

## 4. Tự kiểm tra

**01.02A.** Có nên ghi trực tiếp API key bằng lệnh `ENV` bên trong `Dockerfile` rồi push image lên registry không?

**01.02B.** Vì sao dự án AI không nên viết `scikit-learn` thả nổi mà phải khóa phiên bản chính xác (`==` hoặc lockfile)?

---

**Đáp án ngắn:**

- **01.02A:** **Không.** Giá trị `ENV` đóng cứng vào các layer của image có thể bị đọc lại dễ dàng qua `docker history` / `docker inspect`; secrets bắt buộc phải tiêm vào lúc chạy (runtime) từ Secret Manager hoặc biến môi trường máy chủ.
- **01.02B:** Để đảm bảo tính tái lập giữa máy train, CI và server production, tránh lỗi không tương thích khi nạp artifact (như `.joblib` / checkpoint) hoặc thay đổi hành vi ngầm khi thư viện tự nâng cấp.

[Mục lục phần](../README.md) · [Bài trước](../../01-packaging-and-docker/lessons/01-multistage-docker.md) · [Bài tiếp](../../01-packaging-and-docker/lessons/03-image-optimization-and-security.md)
