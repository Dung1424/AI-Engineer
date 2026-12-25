# Bài 04.01 — Structured Logging, Metrics (p95, chi phí) & Cảnh báo SLO

## 1. Tại sao chỉ nhìn "Độ trễ trung bình (Mean)" sẽ che giấu trải nghiệm tệ?

Giả sử 95 người nhận phản hồi trong `200ms`, còn 5 người phải chờ **`8,000ms` (8 giây)**:
- Độ trễ trung bình (`mean`) nhìn rất đẹp: `590ms`!
- Nhưng **độ trễ phân vị thứ 95 (`p95`)** sẽ lộ ngay sự thật: nhiều khách hàng đang phải chờ hàng giây!

Bốn chỉ số vàng (*Four Golden Signals* + *AI Metrics*) mọi dịch vụ AI Production đều cần ghi theo dạng **Structured JSON Log**:

| Chỉ số | Đo điều gì? | Ví dụ cảnh báo SLO |
| --- | --- | --- |
| **Latency `p50 / p95 / p99`** | Tốc độ phản hồi (kèm `TTFT` cho streaming LLM) | Cảnh báo khi `p95 > 2,500ms` trong 5 phút |
| **Error Rate (`4xx` vs `5xx`)** | Tách rõ lỗi người dùng (`4xx`) khỏi lỗi hệ thống/provider (`5xx`) | **Rollback** khi `5xx >= 2.0%` |
| **AI Quality Proxies** | Tỷ lệ `abstained`, tỷ lệ `fallback`, tỷ lệ `schema_retry` | Cảnh báo nếu tỷ lệ `abstain` vọt từ 10% lên 45% |
| **Cost & Usage** | `input_tokens`, `output_tokens`, chi phí ước tính / giờ, `request_id` | Cảnh báo khi chi phí giờ vượt 2× đường nền |

> **Kéo thử trực tiếp ở Phòng thí nghiệm Triển khai & MLOps bên trên:** mở tab **SLO & Rollback**, kéo thanh `p95`, `5xx` và `PSI` để quan sát khi nào hệ thống kích hoạt cảnh báo Drift vs lệnh **ROLLBACK NGAY**!

## 2. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy sự khác biệt giữa `mean` và `p95` trên cùng một tập 20 lượt gọi API:

```python
import numpy as np

latencies_ms = [180, 210, 195, 220, 205, 190, 230, 215, 200, 185,
                210, 240, 195, 205, 225, 210, 190, 250, 3400, 4800]

mean_ms = float(np.mean(latencies_ms))
p50_ms = float(np.percentile(latencies_ms, 50))
p95_ms = float(np.percentile(latencies_ms, 95))

print(f"Mean = {mean_ms:.1f} ms | p50 = {p50_ms:.1f} ms | p95 = {p95_ms:.1f} ms")
print("Nhận xét: Mean nhìn chỉ ~580ms nhưng p95 đã vọt trên 3,400ms -> cần kiểm tra nút thắt đuôi dài!")
```

## 3. Tự kiểm tra

**04.01A.** Vì sao kỹ sư vận hành luôn theo dõi `p95 / p99` thay vì chỉ xem độ trễ trung bình (`mean`)?

**04.01B.** Ngoài log lỗi kỹ thuật `5xx`, hai chỉ số đặc thù của hệ thống RAG/LLM nên theo dõi liên tục là gì?

---

**Đáp án ngắn:**

- **04.01A:** Vì `mean` dễ bị che lấp bởi đa số request nhanh, trong khi `p95/p99` phản ánh đúng mức độ chậm mà nhóm người dùng chịu trải nghiệm tệ nhất đang gặp phải (tail latency).
- **04.01B:** Tỷ lệ từ chối (`abstention rate` / `fallback rate`), tỷ lệ lỗi parse schema/retry, và mức tiêu thụ token / chi phí theo từng giờ (kèm `model_version` và `index_fingerprint`).

[Mục lục phần](../README.md) · [Bài trước](../../03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md) · [Bài tiếp](../../04-observability-and-portfolio/lessons/02-drift-versioning-and-rollback.md)
