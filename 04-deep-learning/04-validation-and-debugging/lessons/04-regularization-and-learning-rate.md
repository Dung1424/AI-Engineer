# Bài 04.04 — Overfit, dropout, weight decay và learning rate

## 1. Ba núm vặn quan trọng nhất khi tinh chỉnh mạng nơ-ron

> **Thử kéo trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Đường học & Checkpoint**, bấm lần lượt `LR chuẩn`, `LR quá nhỏ`, `LR quá lớn` và kéo thanh **Dropout** để quan sát đường cong Train/Val thay đổi tức thì!

| Núm vặn | Tác dụng chính | Nếu chỉnh QUÁ ĐÀ sẽ ra sao? |
| --- | --- | --- |
| **Learning Rate (`lr`)** | Quyết định kích thước mỗi bước cập nhật trọng số (quan trọng số 1!) | Quá nhỏ → loss bò chậm, chưa kịp học; Quá lớn → loss nhảy loạn xạ hoặc nổ thành `NaN` |
| **Dropout (`p`)** | Khi `train()`, tạm tắt ngẫu nhiên tỷ lệ `p` neuron để ép mạng không phụ thuộc vào vài đường đi duy nhất | **Tăng Dropout quá cao gây Underfit!** Train và Validation đều tụt điểm — tăng Dropout KHÔNG chắc luôn tăng validation accuracy |
| **Weight Decay ($\lambda$)** | Phạt trọng số lớn (tương tự L2 regularization ở Chặng 3), giúp ranh giới quyết định mượt hơn | Quá lớn → kéo trọng số sát `0`, mô hình không đủ sức khớp dữ liệu |

## 2. Kỷ luật với Learning Rate Scheduler

Nhiều hệ thống dùng **Learning Rate Scheduler** (như `ReduceLROnPlateau` hoặc `CosineAnnealingLR`) để giảm dần `lr` khi mô hình gần hội tụ.

**Quy tắc tuyệt đối:** Mọi quyết định giảm `lr` (cũng như chọn Dropout, Weight Decay hay Early Stopping) **CHỈ được dựa trên `Validation loss`**, **TUYỆT ĐỐI KHÔNG dựa trên `Test loss` từng epoch!** Nếu giảm `lr` theo `Test loss`, thông tin tập Test đã chảy ngược vào quá trình huấn luyện và phá hủy tính độc lập của kết quả báo cáo cuối cùng.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng tác động của 3 mức Learning Rate (`0.02`, `0.25`, `1.15`) trên cùng một hàm loss bậc hai $L(w) = (w - 3)^2$:

```python
def run_gd(lr: float, steps: int = 8) -> list[float]:
    w = 0.0
    losses = []
    for _ in range(steps):
        loss = (w - 3.0) ** 2
        losses.append(round(loss, 3))
        grad = 2.0 * (w - 3.0)
        w = w - lr * grad
    return losses


for label, lr in [("LR quá nhỏ", 0.02), ("LR vừa đẹp", 0.25), ("LR quá lớn (nổ!)", 1.15)]:
    print(f"{label:18s} (lr={lr}): {run_gd(lr)}")
```

## 4. Thứ tự chẩn đoán chuẩn khi Validation chưa tốt

1. Kiểm tra **Learning Rate** trước tiên (thử 3 bậc độ lớn, ví dụ `3e-4`, `1e-3`, `3e-3` với Adam).
2. Nhìn **Train vs Validation**:
   - Cả hai cùng kém → đang Underfit → giảm Dropout / giảm Weight Decay / tăng kích thước mạng hoặc train thêm epoch.
   - Train rất đẹp nhưng Validation kém → đang Overfit → thêm Data Augmentation hợp lệ, tăng Weight Decay hoặc thêm Dropout vừa phải (`0.1–0.3`).

## 5. Lỗi hay gặp ngoài thực tế

- **Bật Dropout rất lớn (`0.5`) ngay cho một mạng nhỏ (như `TinyCNN`):** Mạng đã ít neuron mà lại tắt mất một nửa sẽ làm cả Train lẫn Validation sụt giảm mạnh.
- **Đặt Weight Decay lên cả lớp `BatchNorm` / `bias` trong mô hình lớn:** Với `AdamW` trên Transformer, thường tách nhóm tham số để không áp dụng weight decay lên bias và LayerNorm.

## 6. Tự kiểm tra

**04.04A.** Tăng dropout có chắc tăng validation accuracy không?

**04.04B.** Có nên giảm learning rate dựa vào test loss từng epoch không?

---

**Đáp án ngắn:**

- **04.04A:** **Không.** Nếu tăng Dropout quá mức hoặc khi mạng vốn chưa overfit, mạng sẽ bị underfit làm cả train lẫn validation accuracy đều giảm.
- **04.04B:** **Không.** Giảm learning rate theo `test loss` là dùng tập test để điều khiển quá trình huấn luyện (rò rỉ thông tin từ test); scheduler chỉ được nhìn `validation loss` (hoặc theo lịch trình cố định trước).

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/03-debug-with-one-batch.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/05-device-memory-and-reproducibility.md)
