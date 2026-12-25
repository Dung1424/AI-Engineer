# Bài 01.02 — Một neuron: nhân, cộng rồi kích hoạt

## 1. Giải phẫu một neuron nhân tạo trong 10 giây

Đừng để tên gọi "nơ-ron nhân tạo" làm bạn thấy bí hiểm. Về bản chất, **một neuron chỉ làm đúng 2 phép tính cơ bản**:

1. **Tổ hợp tuyến tính (Linear):** nhân từng đặc trưng đầu vào với trọng số tương ứng, cộng lại rồi cộng thêm độ lệch (bias):
   $$z = w_1 x_1 + w_2 x_2 + \dots + w_d x_d + b = w \cdot x + b$$
2. **Kích hoạt phi tuyến (Activation):** đưa $z$ qua một hàm như $\text{ReLU}(z) = \max(0, z)$ để ra đầu ra $a$.

> **Kéo thử trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** mở tab **Neuron & Activation**, thử đặt `w1 = 2`, `w2 = -1`, `b = 1` với `x = [1, 2]` để xem $z$ và $\text{ReLU}(z)$ nhảy số ngay trước mắt.

```mermaid
flowchart LR
    X1["x₁"] -->|"× w₁"| SUM(("∑ + b"))
    X2["x₂"] -->|"× w₂"| SUM
    B["bias b"] --> SUM
    SUM -->|"z"| ACT["ReLU(z) = max(0, z)"]
    ACT --> OUT["Đầu ra a"]
```

## 2. Tự tính tay và đếm tham số của 1 neuron

- **Ví dụ tính tay:** Cho $x = [1, 2]$, $w = [2, -1]$, $b = 1$:
  - $z = (2)(1) + (-1)(2) + 1 = 2 - 2 + 1 = 1$.
  - $\text{ReLU}(1) = \max(0, 1) = 1$.
- **Đếm tham số của 1 neuron nhận $d$ đặc trưng (có bias):**
  - Cần $d$ trọng số $w_1, \dots, w_d$ + **1** tham số bias $b$ → tổng cộng **$d + 1$ tham số**.
  - Ví dụ: nhận 5 đặc trưng có bias → $5 + 1 = \mathbf{6}$ tham số.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để đối chiếu đúng phép tính tay phía trên và thử thay `b = -2` để thấy khi nào ReLU tắt neuron về `0`:

```python
import numpy as np


def single_neuron(x: np.ndarray, w: np.ndarray, b: float) -> tuple[float, float]:
    z = float(np.dot(w, x) + b)
    a = max(0.0, z)  # ReLU
    return z, a


x = np.array([1.0, 2.0])
w = np.array([2.0, -1.0])
b = 1.0

z, a = single_neuron(x, w, b)
print(f"z = {z:.2f}, ReLU(z) = {a:.2f}")
print(f"Số tham số của neuron 5 đầu vào (có bias): {5 + 1}")
```

## 4. Liên hệ thực tế với các Repo AI

- Một lớp phân loại cuối cùng (classification head) trong **Repo 04 (`projects/04-image-classifier`)** hay **Repo 12 (`projects/12-video-analytics`)** thực chất chỉ là tập hợp $K$ neuron song song (một neuron cho mỗi nhãn cảm xúc hoặc vật thể) dùng chung vector đặc trưng đầu vào.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên cộng bias khi đếm tham số:** Nhiều người chỉ lấy số đầu vào $d$ mà quên `+ 1` cho bias (trừ khi cố tình đặt `bias=False`, ví dụ ngay trước lớp `BatchNorm`).
- **Tưởng trọng số khởi tạo toàn `0` là tốt:** Nếu khởi tạo mọi $w = 0$ trong mạng nhiều neuron, mọi neuron tính ra giá trị giống hệt nhau và nhận gradient giống hệt nhau (mất phá vỡ đối xứng — symmetry breaking) nên mạng không học được nhiều đặc trưng khác nhau.

## 6. Tự kiểm tra

**01.02A.** Tính z và ReLU với x=[1,2], w=[2,-1], b=1.

**01.02B.** Một neuron nhận 5 đặc trưng và có bias có bao nhiêu tham số?

---

**Đáp án ngắn:**

- **01.02A:** $z = 2\cdot 1 + (-1)\cdot 2 + 1 = \mathbf{1}$ và $\text{ReLU}(1) = \mathbf{1}$.
- **01.02B:** $5 + 1 = \mathbf{6}$ tham số (5 trọng số $w$ và 1 bias $b$).

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/01-from-ml-to-deep-learning.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/03-activation-functions.md)
