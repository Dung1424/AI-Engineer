# Bài 06.05 — Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng

## 1. Đừng sửa mô hình bằng cảm tính

Khi Validation F1 dừng ở `0.74`, phản xạ thường thấy là "thử đổi sang XGBoost xem có lên không". Cách làm của kỹ sư ML thực chiến đi ngược lại: **mở các ca đoán sai ra xem mô hình đang sai ở đâu trước khi đụng vào code huấn luyện.**

Quy trình **Error Analysis (Phân tích lỗi)** chuẩn gồm 4 bước:

```mermaid
flowchart LR
    A["1. Lấy top FP & FN<br/>trên Validation"] --> B["2. Chia lát cắt<br/>(Slice Analysis)"]
    B --> C["3. Gom nhóm nguyên nhân<br/>& kiểm tra cỡ mẫu"]
    C --> D["4. Chọn 1 cải tiến cụ thể<br/>& đo lại trên CV"]
```

## 2. Lát cắt (Slice Analysis) và bẫy cỡ mẫu nhỏ

Một mô hình có điểm tổng `0.85` vẫn có thể **sụp đổ hoàn toàn trên một nhóm khách hàng cụ thể** (ví dụ: ticket từ kênh `phone` hoặc ticket viết rất ngắn dưới 5 từ).

Tuy nhiên, khi đọc bảng lát cắt, **luôn luôn đọc cột số lượng mẫu (`support` / `n`) trước cột điểm số**:

| Lát cắt (`channel`) | Số mẫu (`n`) | Accuracy | Nhận xét đáng tin cậy? |
| --- | ---: | ---: | --- |
| `email` | 300 | 90.0% | Cỡ mẫu lớn, ước lượng ổn định |
| `chat` | 180 | 78.3% | Cỡ mẫu đủ lớn — **ưu tiên điều tra lỗi ở đây** |
| `vip_hotline` | 3 | 100.0% | **Quá nhỏ (`n=3`)** — chưa thể kết luận chắc chắn tốt hơn `email`! |

Chỉ cần 1 trong 3 mẫu ở `vip_hotline` đoán sai là accuracy tụt ngay từ `100%` xuống `66.7%`. Kết luận dựa trên 3 mẫu giống như tung đồng xu 3 lần ra mặt ngửa rồi khẳng định đồng xu không có mặt sấp.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng báo cáo lát cắt theo kênh (`channel`) và in ra top các mẫu sai tự tin nhất (high-confidence errors) trên tập Validation:

```python
import numpy as np
import pandas as pd

val_df = pd.DataFrame({
    "ticket_id": [f"T{i:03d}" for i in range(1, 13)],
    "channel": [
        "email", "email", "email", "email", "email",
        "chat", "chat", "chat", "chat",
        "vip", "vip", "vip",
    ],
    "y_true": [1, 0, 1, 0, 0, 1, 1, 0, 1, 1, 0, 1],
    "y_prob": [0.91, 0.12, 0.84, 0.25, 0.18, 0.32, 0.41, 0.77, 0.29, 0.88, 0.15, 0.79],
})
val_df["y_pred"] = (val_df["y_prob"] >= 0.5).astype(int)
val_df["correct"] = val_df["y_true"] == val_df["y_pred"]

print("=== Báo cáo theo lát cắt (kèm cỡ mẫu n) ===")
slice_report = (
    val_df.groupby("channel")
    .agg(n=("correct", "size"), accuracy=("correct", "mean"))
    .reset_index()
)
print(slice_report.to_string(index=False))

print("\n=== Top ca sai để đọc bằng mắt ===")
errors = val_df[~val_df["correct"]].copy()
errors["error_type"] = np.where(errors["y_pred"] == 1, "FP (báo nhầm)", "FN (bỏ sót)")
print(errors[["ticket_id", "channel", "y_true", "y_prob", "error_type"]].to_string(index=False))
```

## 4. Kỷ luật với tập Test khi đã lỡ mở xem lỗi

Nếu vì lý do nào đó bạn đọc lỗi trên tập **Test**, phát hiện thiếu một feature quan trọng rồi sửa code và huấn luyện lại vòng mới:

- **Bắt buộc ghi rõ trong báo cáo/model card:** tập Test cũ đã bị dùng cho vòng phân tích lỗi, nên điểm vòng mới trên cùng tập Test đó **không còn là ước lượng hoàn toàn độc lập (held-out)** nữa.
- Cách chuẩn sản xuất: đóng băng vòng đó lại và thu thêm một lô dữ liệu mới hoàn toàn (hoặc tách sẵn một tập *final audit* chưa từng mở ra) cho lần nghiệm thu tiếp theo.

## 5. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Khi cải thiện nhận diện cảm xúc trên khuôn mặt (`face_analytics`), thay vì đổi model mù quáng, phân tích lỗi theo lát cắt *tỷ lệ vùng cắt khuôn mặt (padding)* cho thấy cắt rộng dính nền làm tụt mạnh độ chính xác → chỉnh `pad_ratio` về `0.04` tăng độ chính xác ngay lập tức.
- **Repo 11 (`projects/11-voice-support-agent`):** Đọc transcript các ca bị bot trả lời sai giúp phát hiện ngay nhóm lỗi thiếu mã đơn hàng hoặc lỗi xưng hô, từ đó sửa prompt và state machine có bằng chứng rõ ràng.

## 6. Tự kiểm tra

**06.05A.** Một nhóm 3 mẫu có accuracy=100%. Có đủ cơ sở nói nhóm này chắc chắn tốt hơn nhóm 300 mẫu accuracy=90% không?

**06.05B.** Sau khi đọc lỗi test và sửa feature, điều gì cần được ghi rõ khi báo kết quả vòng tiếp?

---

**Đáp án ngắn:**

- **06.05A:** **Không.** Cỡ mẫu `n = 3` quá nhỏ nên ước lượng accuracy có độ bất định rất lớn (chỉ sai 1 mẫu là còn 66.7%), không đủ cơ sở thống kê để khẳng định tốt hơn nhóm `n = 300`.
- **06.05B:** Cần **ghi rõ công khai** rằng tập test đó đã được dùng để phân tích lỗi và chỉnh feature nên điểm số ở vòng tiếp theo trên cùng tập test **không còn độc lập hoàn toàn** (và cần dữ liệu giữ riêng mới nếu muốn đánh giá lại không thiên lệch).

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/04-feature-inspection.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/01-kmeans.md)
