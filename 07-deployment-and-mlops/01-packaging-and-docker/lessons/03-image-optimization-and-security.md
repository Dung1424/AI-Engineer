# Bài 01.03 — Tối ưu kích thước Image, Healthcheck & Non-root Container

## 1. Ba lớp gia cố bắt buộc trước khi đẩy Container lên Production

1. **`.dockerignore` chặt chẽ:** Loại trừ ngay `.git`, `.venv`, `node_modules`, `outputs`, `runtime`, `*.db`, `__pycache__`, `tests` để không đóng gói dữ liệu nhạy cảm hay file rác vào image.
2. **Chạy bằng tài khoản `non-root` (`USER appuser`):** Mặc định container chạy dưới quyền `root`. Nếu ứng dụng lỡ bị lỗ hổng bảo mật (như RCE qua file tải lên), kẻ tấn công sẽ có quyền `root` ngay trong container. Tạo một user thường không đặc quyền giúp giảm thiểu mạnh bán kính thiệt hại (*least privilege*).
3. **Tách rõ `Liveness` vs `Readiness` Healthcheck:**

```mermaid
flowchart LR
    LB["Load Balancer / Orchestrator"] --> LIVE["GET /health/live<br/>(Process còn sống không? Trả 200 tức thì)"]
    LB --> READY["GET /health/ready<br/>(Model/Index/DB đã nạp xong chưa? Nếu chưa → trả 503, KHÔNG đẩy traffic vào!)"]
```

- Với dịch vụ AI nặng (nạp trọng số ONNX/YOLO/Index mất 3–10 giây lúc khởi động), **Readiness probe** cực kỳ quan trọng: Load Balancer sẽ giữ traffic ở phiên bản cũ cho tới khi container mới nạp xong model và trả `200` ở `/health/ready` (**Zero-downtime deploy**!).

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng cách tách 2 endpoint `/health/live` và `/health/ready` trong lúc model đang nạp:

```python
app_state = {"process_alive": True, "model_loaded": False, "index_loaded": False}


def health_live() -> tuple[int, dict]:
    return (200, {"status": "alive"}) if app_state["process_alive"] else (500, {"status": "dead"})


def health_ready() -> tuple[int, dict]:
    ready = app_state["model_loaded"] and app_state["index_loaded"]
    return (200, {"status": "ready"}) if ready else (503, {"status": "warming_up", **app_state})


print("1. Vừa khởi động (đang nạp model):", "live=", health_live()[0], "| ready=", health_ready())
app_state["model_loaded"] = True
app_state["index_loaded"] = True
print("2. Sau khi nạp xong model & index:", "live=", health_live()[0], "| ready=", health_ready())
```

## 3. Tự kiểm tra

**01.03A.** Khác nhau cốt lõi giữa `/health/live` (liveness) và `/health/ready` (readiness) ở một dịch vụ AI là gì?

**01.03B.** Tại sao container chạy dịch vụ AI nên chuyển sang `USER appuser` thay vì giữ mặc định `root`?

---

**Đáp án ngắn:**

- **01.03A:** `Liveness` chỉ kiểm tra tiến trình còn sống (nếu chết thì restart container), còn `Readiness` kiểm tra mô hình/index/DB đã nạp xong và sẵn sàng nhận traffic hay chưa (nếu chưa thì trả `503` để Load Balancer tạm không đẩy request vào).
- **01.03B:** Để tuân thủ nguyên tắc quyền hạn tối thiểu (*least privilege*), giảm thiểu thiệt hại nếu ứng dụng gặp lỗ hổng bảo mật bên trong container.

[Mục lục phần](../README.md) · [Bài trước](../../01-packaging-and-docker/lessons/02-secrets-and-reproducibility.md) · [Bài tiếp](../../02-ci-cd-and-testing/lessons/01-ci-pipeline-for-ai.md)
