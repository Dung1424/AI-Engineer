# Bài 02.03 — Smoke Test sau Deploy & Tự động chặn phát hành lỗi

## 1. Build xanh ≠ Deploy chạy đúng!

Một hình ảnh Docker build thành công 100% vẫn có thể **chết ngay sau khi deploy** vì:
- Quên gắn 1 biến môi trường trên Cloud Run / Server,
- Nhầm cổng (`PORT=8080` của Cloud Run nhưng container vẫn nghe cứng `8000`),
- Đường dẫn tệp model ONNX / index artifact bị thiếu quyền đọc cho `appuser`.

Vì vậy, bước cuối cùng của mọi pipeline CD là **Post-deploy Smoke Test** tự động gọi vào URL mới vừa triển khai:

```mermaid
flowchart LR
    DEP["Deploy phiên bản mới<br/>(Chưa cắt 100% traffic)"] --> S1["1. GET /health/ready → 200 OK"]
    S1 --> S2["2. POST /predict với 1 mẫu chuẩn → 200 + đúng schema + có model_version"]
    S2 --> S3["3. POST /predict với 1 mẫu rác → 400/422 (KHÔNG 500!)"]
    S3 -->|"Tất cả ĐẠT"| CUT["Chuyển traffic sang bản mới"]
    S3 -->|"Bất kỳ bước nào FAIL"| RB["Tự động Rollback về revision cũ!"]
```

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa kịch bản Smoke Test 3 bước sau deploy (kiểm tra cả đường thành công lẫn đường từ chối đầu vào sai):

```python
def run_smoke_suite(responses: dict[str, tuple[int, dict]]) -> bool:
    checks = [
        ("ready_200", responses["ready"][0] == 200 and responses["ready"][1].get("status") == "ready"),
        ("valid_200_schema", responses["valid"][0] == 200 and "model_version" in responses["valid"][1]),
        ("invalid_4xx_not_500", 400 <= responses["invalid"][0] < 500),
    ]
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    return all(ok for _, ok in checks)


ok_deploy = {
    "ready": (200, {"status": "ready"}),
    "valid": (200, {"label": "positive", "model_version": "v2.1"}),
    "invalid": (422, {"detail": "invalid input"}),
}
print("Kết quả Smoke Test:", "CHO CẮT TRAFFIC" if run_smoke_suite(ok_deploy) else "ROLLBACK NGAY!")
```

## 3. Tự kiểm tra

**02.03A.** Vì sao Smoke Test sau deploy nên thử cả 1 đầu vào sai (kỳ vọng `400/422`) bên cạnh đầu vào đúng?

**02.03B.** Nếu Smoke Test thất bại trên phiên bản mới vừa deploy, hệ thống CD nên làm gì?

---

**Đáp án ngắn:**

- **02.03A:** Để xác nhận lớp kiểm tra hợp đồng đầu vào (Pydantic/validation) và xử lý ngoại lệ hoạt động đúng trong môi trường thật, không trả về `500 Internal Server Error` hay làm lộ stack trace.
- **02.03B:** Ngừng chuyển traffic sang bản mới và **tự động Rollback** giữ nguyên/quay về revision ổn định trước đó, đồng thời gửi cảnh báo cho đội kỹ thuật.

[Mục lục phần](../README.md) · [Bài trước](../../02-ci-cd-and-testing/lessons/02-tiered-testing-and-eval-gate.md) · [Bài tiếp](../../03-serving-and-scaling/lessons/01-fastapi-workers-and-streaming.md)
