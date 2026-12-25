# Bài 06.03 — Ghép các bước thành vòng huấn luyện

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một **vòng huấn luyện (Training Loop)** — dù là 10 dòng NumPy ở bài này hay code huấn luyện GPT/Llama — đều quay đúng **4 bước cố định** dưới đây:

```mermaid
flowchart LR
    F["1. Forward: pred = w·x + b"] --> L["2. Loss: MSE(pred, y)"]
    L --> B["3. Backward: tính grad_w, grad_b"]
    B --> U["4. Update: w -= η·grad_w, b -= η·grad_b"]
    U -->|"Lặp lại N bước (giữ nguyên x, y)"| F
```

- **Thứ giữ nguyên:** Dữ liệu huấn luyện `(x, y)` và tốc độ học `η`.
- **Thứ đổi sau mỗi bước:** Tham số `(w, b)` → tạo `pred`, `errors`, `gradient` và `Loss` mới (không bao giờ dùng lại gradient cũ!).

## 2. Kiểm tra bước đầu tiên bằng tay (Mốc chống bug kinh điển)

Với bộ dữ liệu `x = [0, 1, 2, 3]`, `y = [1, 3, 5, 7]` (đáp án đúng là `y = 2x + 1`), khởi tạo `w = 0, b = 0`:

| Bước | `w` | `b` | `errors = pred - y` | `grad_w`, `grad_b` | `MSE` |
| :---: | ---: | ---: | --- | --- | ---: |
| `0` *(trước học)* | `0.00` | `0.00` | `[-1, -3, -5, -7]` | `-17.0`, `-8.0` | **`21.000`** |
| `1` *(với `η=0.05`)* | `0.85` | `0.40` | `[-0.6, -1.75, -2.9, -4.05]` | … | **`7.059`** |

> **Phân biệt `Step` vs `Epoch`:**
> - **Epoch:** 1 lượt mô hình đi qua **hết toàn bộ** tập train.
> - **Step (bước cập nhật):** 1 lần cập nhật trọng số. Nếu chia dữ liệu thành 10 mini-batch thì `1 epoch = 10 steps` (còn ở bài này dùng toàn bộ train mỗi lần nên `1 epoch = 1 step`).

![Không gian tham số và lịch sử loss](../../figures/loss_landscape.png)

## 3. Chạy thử ngay toàn bộ vòng huấn luyện bằng Python

```python
import numpy as np

x = np.array([0.0, 1.0, 2.0, 3.0])
y = np.array([1.0, 3.0, 5.0, 7.0])
w, b, lr = 0.0, 0.0, 0.05
history = [float(np.mean((w * x + b - y) ** 2))]

for step in range(1, 201):
    errors = (w * x + b) - y
    grad_w = float(2 * np.mean(errors * x))
    grad_b = float(2 * np.mean(errors))
    w -= lr * grad_w
    b -= lr * grad_b
    history.append(float(np.mean((w * x + b - y) ** 2)))
    if step in (1, 10, 50, 200):
        print(f"Bước {step:>3}: w={w:.4f}, b={b:.4f}, MSE={history[-1]:.6f}")

print("Tổng số điểm trong lịch sử (gồm bước 0):", len(history))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Train Loss = 0 chưa có nghĩa model giỏi ngoài đời:** Nếu chỉ có 1 điểm `x = 2, y = 5`, có vô số đường thẳng đi qua (`2w + b = 5`, ví dụ `w=2, b=1` hoặc `w=1, b=3`) đều cho `train loss = 0` nhưng đoán lệch hoàn toàn ở `x = 3`!

## Tự làm

**06.03A.** Nếu chạy `20` bước, lịch sử có bao nhiêu giá trị khi lưu cả loss trước học?

**06.03B.** Nêu hai cặp `w, b` khác nhau đều khớp `x=2, y=5`. Dự đoán tại `x=3` của chúng có giống nhau không?

> **Mẹo kiểm nhanh:** Câu A đếm từ bước `0` tới bước `20` (`20 + 1 = 21`); câu B chọn thử `w=2, b=1` và `w=1, b=3` rồi thay `x=3`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự viết hoàn chỉnh vòng huấn luyện 4 bước bằng NumPy, đối chiếu được bước đầu bằng tay và phân biệt rõ `step` với `epoch`.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/02-gradient-descent-step.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/04-evaluation-and-inference.md)
