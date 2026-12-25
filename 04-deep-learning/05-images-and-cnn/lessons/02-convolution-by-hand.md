# Bài 05.02 — Convolution: một bộ lọc trượt dùng chung trọng số

## 1. Tại sao không dùng `nn.Linear` thẳng cho ảnh lớn?

Một bức ảnh màu `224 × 224 × 3` có tới `150,528` pixel. Nếu nối thẳng vào lớp `Linear` 1,000 neuron, chỉ riêng lớp đầu đã ngốn **150 triệu tham số** — vừa khổng lồ vừa bỏ qua hoàn toàn cấu trúc lân cận 2D của hình ảnh (một con mèo đứng góc trái hay góc phải đều cùng là con mèo!).

**Convolution (Tích chập 2D — `nn.Conv2d`)** giải quyết cực kỳ tinh tế bằng **một bộ lọc nhỏ (kernel)** trượt khắp bức ảnh và **dùng chung đúng một bộ trọng số** ở mọi vị trí:

- Tại mỗi vị trí đặt kernel, chỉ làm đúng 2 việc: **nhân từng cặp ô tương ứng rồi cộng tổng lại** (cộng bias nếu có).

![Vùng hai nhân hai được chọn, kernel và bốn kết quả của phép trượt](../../figures/convolution-by-hand.png)

> **Bấm thử trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Phép trượt Conv2D**, bấm vào từng ô kết quả bên phải để thấy vùng ảnh `2×2` sáng xanh bên trái và phép tính `a×k1 + b×k2 + ...` chạy trực tiếp!

## 2. Tự tính tay phép trượt & Đếm tham số của `Conv2d`

### a) Tự tính 1 vị trí tích chập

Vùng ảnh $2 \times 2$: `[[2, 3], [5, 6]]` và kernel `[[1, 0], [0, -1]]`:

$$(2)(1) + (3)(0) + (5)(0) + (6)(-1) = 2 + 0 + 0 - 6 = \mathbf{-4}$$

### b) Công thức đếm tham số của `nn.Conv2d(C_in, C_out, K)` (có bias)

Mỗi bộ lọc đầu ra (trong số $C_{\text{out}}$ bộ lọc) phải phủ xuyên qua **tất cả $C_{\text{in}}$ kênh đầu vào**, với cửa sổ $K \times K$, cộng thêm 1 bias:

$$\text{Params} = C_{\text{out}} \times (C_{\text{in}} \times K \times K + 1)$$

Ví dụ `Conv2d(in_channels=3, out_channels=8, kernel_size=3)` có bias:
- Mỗi bộ lọc cần $3 \times 3 \times 3 = 27$ trọng số + $1$ bias = $28$ tham số.
- Có 8 bộ lọc đầu ra → $8 \times 28 = 216 + 8 = \mathbf{224}$ tham số! (So với hàng trăm nghìn tham số của lớp `Linear`!)

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để đối chiếu đúng cả phép nhân vùng `[[2, 3], [5, 6]]` và công thức đếm tham số `Conv2d(3, 8, 3)`:

```python
import numpy as np

# 1. Tính tay 1 vị trí tích chập
patch = np.array([[2, 3], [5, 6]])
kernel = np.array([[1, 0], [0, -1]])
conv_val = int(np.sum(patch * kernel))
print("Tổng nhân từng ô patch * kernel =", conv_val)

# 2. Đếm tham số Conv2d(in_channels=3, out_channels=8, kernel_size=3, bias=True)
c_in, c_out, k = 3, 8, 3
weights = c_out * c_in * k * k
biases = c_out
print(f"Conv2d({c_in}, {c_out}, {k}): weights={weights} + bias={biases} = {weights + biases} tham số")
```

## 4. Liên hệ thực tế với các Repo AI

- Trong **Repo 04 (`projects/04-image-classifier`)** và **Repo 12 (`projects/12-video-analytics`)**, các lớp `Conv2d` đầu tiên của ResNet/YOLO tự học các bộ lọc phát hiện cạnh dọc, cạnh ngang, góc, độ tương phản (giống các nút chọn sẵn trong tab **Phép trượt Conv2D**), còn các lớp sâu hơn kết hợp chúng lại thành bánh xe, biển báo hay khuôn mặt.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên nhân với `C_in` khi đếm tham số `Conv2d`:** Một bộ lọc `3×3` đi vào ảnh RGB (`C_in = 3`) thực chất là khối 3D kích thước `3 × 3 × 3 = 27` trọng số, **không phải** 9 trọng số!

## 6. Tự kiểm tra

**05.02A.** Vùng [[2,3],[5,6]] nhân kernel [[1,0],[0,−1]] rồi cộng cho giá trị nào?

**05.02B.** Conv2d(3,8,3) có bias có bao nhiêu tham số?

---

**Đáp án ngắn:**

- **05.02A:** $2\cdot 1 + 3\cdot 0 + 5\cdot 0 + 6\cdot(-1) = \mathbf{-4}$.
- **05.02B:** $8 \times (3 \times 3 \times 3 + 1) = 8 \times 28 = \mathbf{224}$ tham số (`216` trọng số + `8` bias).

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/01-image-to-tensor.md) · [Bài tiếp](../../05-images-and-cnn/lessons/03-padding-stride-and-pooling.md)
