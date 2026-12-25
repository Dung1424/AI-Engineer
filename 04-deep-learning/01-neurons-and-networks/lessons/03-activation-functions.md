# Bài 01.03 — Activation: vì sao cần ReLU, sigmoid hoặc tanh

## 1. So sánh nhanh 3 hàm kích hoạt nền tảng

Hàm kích hoạt (**activation**) là thứ bẻ cong các đường thẳng tuyến tính để mạng nơ-ron học được hình ảnh, âm thanh và quy luật phức tạp.

![Ba activation trên cùng khoảng giá trị đầu vào](../../figures/activation-functions.png)

> **Thử kéo trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Neuron & Activation**, đổi giữa **ReLU**, **Sigmoid**, **Tanh** rồi kéo `b` về `-4` hoặc `+4` để xem **Đạo hàm cục bộ** tụt về `0` như thế nào!

| Hàm kích hoạt | Công thức | Miền đầu ra | Khi nào dùng? | Điểm yếu cần biết |
| --- | --- | --- | --- | --- |
| **ReLU** | $\max(0, z)$ | $[0, +\infty)$ | **Mặc định cho lớp ẩn** (MLP, CNN) — nhanh, ít triệt tiêu gradient ở vùng dương | $z \le 0$ cho đạo hàm $= 0$ (*Dead ReLU*) |
| **Sigmoid** | $\frac{1}{1 + e^{-z}}$ | $(0, 1)$ | Chuyển 1 logit thành xác suất nhị phân (khi suy luận) | Khi $\lvert z \rvert$ lớn, đạo hàm gần `0` (*vanishing gradient*) |
| **Tanh** | $\frac{e^z - e^{-z}}{e^z + e^{-z}}$ | $(-1, 1)$ | Một số cổng RNN/LSTM hoặc đầu ra cần đối xứng quanh `0` | Vẫn bão hòa ở hai đầu như Sigmoid |

## 2. Tại sao KHÔNG đặt `Sigmoid` trước `BCEWithLogitsLoss`?

Đây là một trong những lỗi kinh điển nhất khi viết code PyTorch cho phân loại nhị phân:

- Đúng như tên gọi, `BCEWithLogitsLoss` nhận **logits thô** $z \in (-\infty, +\infty)$ và tự gộp `sigmoid + log` bên trong bằng thủ thuật *log-sum-exp* để **ổn định số học** (tránh `log(0) = -inf` hoặc `NaN`).
- Nếu bạn tự gắn `Sigmoid` ở cuối mạng rồi vẫn truyền vào `BCEWithLogitsLoss`, PyTorch sẽ áp dụng **Sigmoid HAI LẦN liên tiếp!** Khi đó đầu ra không bao giờ xuống dưới $\sigma(0) = 0.5$ được nữa và mô hình học sai hoàn toàn.

Quy tắc nhớ nhanh:
- **Lúc train với `BCEWithLogitsLoss` / `CrossEntropyLoss`:** mô hình trả về **logits thô** (không có Sigmoid/Softmax ở lớp cuối).
- **Lúc suy luận (inference) cần hiện xác suất `%` cho người dùng:** mới gọi `torch.sigmoid(logits)` hoặc `torch.softmax(logits, dim=-1)`.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tính `ReLU([-4, 1, 5])` và minh họa sự khác biệt giữa Sigmoid đúng (1 lần) vs lỗi Sigmoid 2 lần:

```python
import numpy as np

z = np.array([-4.0, 1.0, 5.0])
relu_z = np.maximum(0.0, z)
sigmoid_z = 1.0 / (1.0 + np.exp(-z))
tanh_z = np.tanh(z)

print("Đầu vào z:   ", z)
print("ReLU(z):     ", relu_z)
print("Sigmoid(z):  ", np.round(sigmoid_z, 4))
print("Tanh(z):     ", np.round(tanh_z, 4))

# Minh họa lỗi áp dụng Sigmoid 2 lần: giá trị nhỏ nhất bị kẹt trên 0.5!
double_sigmoid = 1.0 / (1.0 + np.exp(-sigmoid_z))
print("Sigmoid 2 lần (SAI!):", np.round(double_sigmoid, 4))
```

## 4. Liên hệ thực tế với các Repo AI

- Trong các kiến trúc hiện đại như **Transformer / LLM (Chặng 5)** và các model YOLO/ViT (Repo 12), các biến thể mượt hơn của ReLU như **GELU** và **SiLU (Swish)** rất phổ biến — chúng có cùng vai trò phá tuyến tính nhưng mượt hơn tại điểm $z = 0$.

## 5. Lỗi hay gặp ngoài thực tế

- **Đặt `ReLU` ngay ở lớp đầu ra cuối cùng của bài toán hồi quy có giá trị âm** hoặc trước `CrossEntropyLoss`: làm cụt toàn bộ logit âm về `0`, khiến xác suất bị méo nặng.
- **Đặt `Softmax` ở cuối `forward()` rồi truyền vào `nn.CrossEntropyLoss()`:** giống hệt lỗi Sigmoid 2 lần với `BCEWithLogitsLoss`.

## 6. Tự kiểm tra

**01.03A.** ReLU của [-4,1,5] là gì?

**01.03B.** Vì sao không đặt sigmoid trước BCEWithLogitsLoss?

---

**Đáp án ngắn:**

- **01.03A:** `ReLU([-4, 1, 5])` = **`[0, 1, 5]`**.
- **01.03B:** Vì `BCEWithLogitsLoss` đã tự tính `sigmoid` gộp với binary cross-entropy bên trong để ổn định số học; đặt thêm `sigmoid` trước đó sẽ khiến sigmoid bị áp dụng **hai lần** và phá hỏng loss/gradient.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/02-one-neuron.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/04-layers-and-parameter-counts.md)
