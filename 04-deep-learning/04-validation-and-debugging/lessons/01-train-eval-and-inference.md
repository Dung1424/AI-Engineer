# Bài 04.01 — train, eval và no_grad là những công tắc khác nhau

## 1. Hai công tắc độc lập mà người mới hay tưởng là một

Trong PyTorch, khi chuyển từ **Huấn luyện (Train)** sang **Đánh giá / Phục vụ API (Validation / Inference)**, bạn phải bật **CẢ HAI** công tắc vì chúng điều khiển hai cơ chế hoàn toàn khác nhau:

| Công tắc | Điều khiển cái gì? | Có tự thay thế công tắc kia không? |
| --- | --- | --- |
| **`model.eval()`** (ngược với `model.train()`) | Đổi hành vi các lớp đặc biệt: **tắt Dropout** (không bỏ ngẫu nhiên neuron) và bảo **BatchNorm dùng `running_mean / running_var` đã học** thay vì tính lại theo batch hiện tại | **KHÔNG tự tắt gradient!** Autograd vẫn xây đồ thị và tốn RAM nếu bạn không kèm `no_grad`/`inference_mode` |
| **`with torch.inference_mode():`** (hoặc `torch.no_grad()`) | **Tắt Autograd**, không lưu đồ thị tính toán, tiết kiệm mạnh RAM và tăng tốc suy luận | **KHÔNG tự tắt Dropout hay khóa BatchNorm!** |

```mermaid
flowchart LR
    V["Bắt đầu Validation / API Inference"] --> E["1. model.eval()<br/>Tắt Dropout + khóa running stats của BatchNorm"]
    E --> N["2. with torch.inference_mode():<br/>Tắt Autograd, tiết kiệm RAM, chạy nhanh"]
    N --> P["logits = model(x)"]
```

## 2. Cạm bẫy sâu của `BatchNorm` khi đóng băng backbone

Giả sử bạn đóng băng trọng số của lớp `BatchNorm` bằng `p.requires_grad = False` (tắt học $\gamma, \beta$), **nhưng vẫn để lớp đó ở chế độ `train()`**:

- Trọng số $\gamma, \beta$ đúng là không được `optimizer` cập nhật,
- **NHƯNG các buffer thống kê `running_mean` và `running_var` VẪN TIẾP TỤC BỊ CẬP NHẬT** sau mỗi lần forward theo dữ liệu batch mới!

Vì vậy, muốn đóng băng hoàn toàn một backbone có `BatchNorm` (sẽ gặp lại ngay ở Phần 06 Transfer Learning), bạn phải làm **cả hai**: đặt `requires_grad = False` **VÀ** giữ `backbone.eval()`.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng sự khác biệt hành vi của Dropout và BatchNorm giữa chế độ `train` và `eval`:

```python
import numpy as np

rng = np.random.default_rng(42)
x = np.array([2.0, 4.0, 6.0, 8.0])

# 1. Dropout: train mode ngẫu nhiên tắt bớt neuron; eval mode giữ nguyên 100%
def apply_dropout(vec: np.ndarray, p: float, training: bool) -> np.ndarray:
    if not training or p == 0.0:
        return vec
    mask = (rng.random(vec.shape) >= p).astype(float)
    return vec * mask / (1.0 - p)  # inverted dropout

print("Dropout train() lần 1:", np.round(apply_dropout(x, p=0.5, training=True), 2))
print("Dropout train() lần 2:", np.round(apply_dropout(x, p=0.5, training=True), 2))
print("Dropout eval() ổn định:", np.round(apply_dropout(x, p=0.5, training=False), 2))

# 2. BatchNorm buffer: ngay cả khi không cập nhật gamma/beta, train() vẫn đẩy running_mean!
running_mean = 0.0
batch_mean = float(x.mean())
momentum = 0.1
running_mean_if_train = (1 - momentum) * running_mean + momentum * batch_mean
print(f"\nBatchNorm running_mean: eval() giữ {running_mean:.2f} | train() bị đổi thành {running_mean_if_train:.2f}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Project chữ số Chặng 4:** Lớp `InferenceService` luôn gọi `model.eval()` ngay khi nạp checkpoint và bọc mọi dự đoán trong `with torch.inference_mode():`. Nếu quên `model.eval()`, cùng một bức ảnh gửi lên API hai lần liên tiếp sẽ cho ra hai xác suất khác nhau vì Dropout vẫn đang bật!

## 5. Lỗi hay gặp ngoài thực tế

- **Quên gọi `model.train()` lại ở đầu epoch tiếp theo sau khi chạy xong Validation:** Nếu cuối epoch 1 bạn gọi `model.eval()` để chấm Val mà quên bật lại `model.train()` ở đầu epoch 2, từ epoch 2 trở đi Dropout bị tắt vĩnh viễn!

## 6. Tự kiểm tra

**04.01A.** model.eval có tự tắt gradient không?

**04.01B.** Đóng băng parameter của BatchNorm có chắc running_mean không đổi nếu vẫn train mode không?

---

**Đáp án ngắn:**

- **04.01A:** **Không.** `model.eval()` chỉ đổi hành vi của các lớp như Dropout và BatchNorm; để tắt tính gradient phải bọc thêm `torch.no_grad()` hoặc `torch.inference_mode()`.
- **04.01B:** **Không.** `running_mean` và `running_var` là buffer cập nhật ngay trong bước forward khi đang ở `train()` mode, bất kể `requires_grad` của parameter đã tắt hay chưa. Phải gọi `.eval()` cho lớp BatchNorm đó để khóa hoàn toàn.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/05-loss-shapes-and-stability.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/02-metrics-and-checkpoints.md)
