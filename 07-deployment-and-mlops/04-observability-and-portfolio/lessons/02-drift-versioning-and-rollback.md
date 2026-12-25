# Bài 04.02 — Giám sát Data Drift, Phiên bản Model & Rollback không hoảng loạn

## 1. Khi nào mô hình suy giảm dù code không hề có lỗi `500`?

Đây là sự cố nguy hiểm nhất của ML/AI Production (**Silent Failure**): server trả `200 OK` mượt mà suốt cả tháng, nhưng chất lượng dự đoán tụt dần vì **dữ liệu thực tế đã đổi khác (Data Drift / Concept Drift)** — xem trực tiếp trong **Repo 09 (`projects/09-prediction-anomaly`)**!

Chỉ số phổ biến nhất để đo **Data Drift** là **PSI (Population Stability Index)**:

| Giá trị PSI | Ý nghĩa chẩn đoán | Hành động đề xuất |
| --- | --- | --- |
| `PSI < 0.10` | Phân phối ổn định | Tiếp tục theo dõi bình thường |
| `0.10 ≤ PSI < 0.25` | Bắt đầu có dịch chuyển nhẹ | Lấy mẫu kiểm tra lát cắt, chuẩn bị dữ liệu mới |
| **`PSI ≥ 0.25`** | **Drift nghiêm trọng!** | Kiểm tra nguồn dữ liệu/camera/parser → gán nhãn mẫu mới & đánh giá retrain |

## 2. Kỷ luật Phiên bản & Rollback 1 chạm

Muốn rollback trong **30 giây** khi phiên bản mới gặp sự cố, bạn phải luôn khóa và gắn phiên bản cho **bộ tứ bất biến (Immutable Bundle)**:
1. `code_sha` (commit Git / Docker image tag không dùng `:latest`!),
2. `model_version` (weights/pipeline + threshold),
3. `prompt_version` (nếu có LLM),
4. `index_fingerprint` (nếu có RAG).

Tuyệt đối không dùng tag Docker `:latest` trên Production — vì nếu ghi đè `:latest`, bạn **mất luôn bản cũ để quay lui**!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự tính **PSI** giữa phân phối tham chiếu lúc train (`expected`) và phân phối thực tế tuần này (`actual`):

```python
import numpy as np


def compute_psi(expected: np.ndarray, actual: np.ndarray, eps: float = 1e-6) -> float:
    e = np.clip(expected, eps, 1.0)
    a = np.clip(actual, eps, 1.0)
    return float(np.sum((a - e) * np.log(a / e)))


ref_dist = np.array([0.25, 0.35, 0.25, 0.15])
live_stable = np.array([0.24, 0.36, 0.25, 0.15])
live_drifted = np.array([0.08, 0.22, 0.35, 0.35])

print(f"PSI tuần ổn định:  {compute_psi(ref_dist, live_stable):.4f} (< 0.10 -> Ổn định)")
print(f"PSI tuần bị drift: {compute_psi(ref_dist, live_drifted):.4f} (>= 0.25 -> CẢNH BÁO DRIFT NẶNG!)")
```

## 4. Tự kiểm tra

**04.02A.** Vì sao tuyệt đối không nên deploy Docker image bằng tag `:latest` trên môi trường Production?

**04.02B.** Khi chỉ số `PSI >= 0.25`, ta có nên tự động retrain mù quáng ngay lập tức mà không kiểm tra dữ liệu đầu vào không?

---

**Đáp án ngắn:**

- **04.02A:** Vì tag `:latest` có thể bị ghi đè, làm mất khả năng truy vết chính xác bản nào đang chạy và **không thể rollback nhanh** về đúng bản ổn định trước đó (phải dùng tag bất biến như commit SHA hoặc semver `v1.4.2`).
- **04.02B:** **Không.** Drift cao có thể do **lỗi pipeline dữ liệu / đổi đơn vị / hỏng cảm biến hoặc camera** chứ không phải do hành vi thật thay đổi; phải kiểm tra chất lượng dữ liệu trước rồi mới lấy mẫu gán nhãn kiểm chứng và retrain.

[Mục lục phần](../README.md) · [Bài trước](../../04-observability-and-portfolio/lessons/01-logging-metrics-and-alerts.md) · [Bài tiếp](../../04-observability-and-portfolio/lessons/03-portfolio-and-interview-playbook.md)
