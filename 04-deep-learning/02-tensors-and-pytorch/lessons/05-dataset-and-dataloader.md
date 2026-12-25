# Bài 02.05 — Dataset, DataLoader và mini-batch

## 1. Tại sao không nhồi cả triệu ảnh vào một lần tính?

- Nếu đưa **toàn bộ dataset** vào một lần forward (*full-batch*), RAM/VRAM sẽ tràn ngay lập tức và cập nhật trọng số rất chậm.
- Nếu đưa **từng 1 ảnh một**, GPU gần như ngồi chơi vì không tận dụng được tính toán song song và gradient rung lắc dữ dội.

Giải pháp chuẩn là **Mini-Batch** với bộ đôi PyTorch:

- **`Dataset`:** định nghĩa *cách lấy 1 mẫu thứ `i`* (`__getitem__`) và *tổng số mẫu* (`__len__`).
- **`DataLoader`:** tự động gom từng lô `batch_size` mẫu thành 1 tensor `[N, ...]`, xáo trộn mỗi epoch (`shuffle=True` cho Train, `shuffle=False` cho Val/Test).

```mermaid
flowchart LR
    D["Dataset<br/>130 mẫu"] -->|"batch_size=64, drop_last=False"| B1["Batch 1: 64 mẫu"]
    D --> B2["Batch 2: 64 mẫu"]
    D --> B3["Batch 3 (dư): 2 mẫu"]
    B1 & B2 & B3 --> S["1 epoch = 3 optimizer steps<br/>2 epoch = 6 optimizer steps"]
```

## 2. Tự tính số bước cập nhật (`optimizer step`)

Với `130` mẫu, `batch_size = 64`, `drop_last = False`:

- Số batch mỗi epoch = $\lceil 130 / 64 \rceil = 3$ batch (gồm 64, 64 và 2 mẫu).
- Nếu mỗi batch chạy 1 `optimizer.step()`, thì sau **2 epoch** có:
  $$3 \times 2 = \mathbf{6} \text{ optimizer steps}$$

## 3. Cạm bẫy Leakage kinh điển khi làm Augmentation

Giả sử bạn có 100 ảnh gốc, bạn tạo trước 5 bản xoay/lật cho mỗi ảnh thành 500 ảnh, **rồi mới chia ngẫu nhiên sang Train và Test**.

**Đó là rò rỉ dữ liệu nghiêm trọng (data leakage)!** Vì bản gốc và các bản biến thể gần như giống hệt nhau sẽ bị chia nằm ở cả hai bên — mô hình chỉ cần thuộc lòng bản xoay nhẹ ở Train là đoán đúng 99% bản gốc ở Test.

**Luật bắt buộc:**
1. **Chia `Train / Val / Test` trên ảnh gốc TRƯỚC.**
2. **Chỉ áp dụng Augmentation trong `Dataset` của tập `Train`** (không áp dụng cho Val/Test).

## 4. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng số batch, kích thước batch cuối cùng và tổng số step sau 2 epoch:

```python
import math


def count_steps(n_samples: int, batch_size: int, epochs: int, drop_last: bool = False) -> tuple[list[int], int]:
    if drop_last:
        batches = [batch_size] * (n_samples // batch_size)
    else:
        full = n_samples // batch_size
        rem = n_samples % batch_size
        batches = [batch_size] * full + ([rem] if rem else [])
    return batches, len(batches) * epochs


batches, total_steps = count_steps(n_samples=130, batch_size=64, epochs=2, drop_last=False)
print("Kích thước từng batch trong 1 epoch:", batches)
print("Số batch/epoch:", len(batches), "| Tổng optimizer step trong 2 epoch:", total_steps)
print("Số batch tính bằng ceil:", math.ceil(130 / 64))
```

## 5. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Khi huấn luyện hoặc đánh giá trên dữ liệu video, nhiều frame liên tiếp cách nhau chỉ 1/30 giây trông gần như y hệt nhau. Phải chia theo **nhóm video / cảnh quay** (tương tự `GroupKFold`), tuyệt đối không cắt tất cả frame ra rồi trộn ngẫu nhiên vào Train/Test.

## 6. Lỗi hay gặp ngoài thực tế

- **Bật `shuffle=True` cho `val_loader` / `test_loader`:** Không sai điểm tổng nhưng làm rối thứ tự khi bạn muốn ghép dự đoán với `sample_id` để soi từng ảnh sai! Luôn giữ `shuffle=False` cho Val/Test.
- **Batch cuối chỉ còn 1 mẫu khi có `BatchNorm`:** Ở chế độ `train()`, `BatchNorm` tính phương sai trên 1 mẫu sẽ bị lỗi (`Expected more than 1 value per channel`). Khi đó cần đặt `drop_last=True` cho `train_loader`.

## 7. Tự kiểm tra

**02.05A.** Có 130 mẫu, batch 64, không drop_last: 2 epoch có bao nhiêu optimizer step nếu mỗi batch một step?

**02.05B.** Có nên tạo 5 bản biến thể của ảnh rồi chia ngẫu nhiên tất cả các bản sang train/test không?

---

**Đáp án ngắn:**

- **02.05A:** Mỗi epoch có $\lceil 130 / 64 \rceil = 3$ batch (64, 64, 2), nên 2 epoch có $3 \times 2 = \mathbf{6}$ optimizer step.
- **02.05B:** **Không.** Làm vậy khiến các biến thể gần giống nhau của cùng một ảnh gốc rơi vào cả Train và Test (data leakage), làm kết quả Test cao giả tạo. Phải chia Train/Test trước rồi mới augment riêng tập Train.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/04-module-and-batches.md) · [Bài tiếp](../../03-autograd-and-training/lessons/01-chain-rule-by-hand.md)
