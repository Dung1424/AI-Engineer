# Bài 03.04 — Regularization: hạn chế độ linh hoạt của model

> **Thử kéo thanh trượt `Phạt Ridge α` ở khung Mô phỏng phía trên** (đặc biệt khi bật “+ Thêm điểm ngoại lệ”) rồi bấm **“Tự tìm w, b tối ưu”** để thấy Ridge kéo độ dốc `w` nhỏ lại tránh bị ngoại lệ lôi đi!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Khi có nhiều đặc trưng hoặc dữ liệu nhỏ, mô hình hồi quy thường cố uốn éo bằng các hệ số khổng lồ (`w = +500`, `w = -498`) để khớp sát mọi nhiễu trên Train → ra Validation đoán sai nặng!

**Regularization (Điều chuẩn)** cộng thêm một **khoản phạt độ lớn trọng số** ngay vào hàm Loss để ép mô hình giữ trọng số gọn nhẹ:

| Thuật toán | Hàm mục tiêu tối ưu | Hiệu ứng nổi bật |
| --- | --- | --- |
| **Ridge (L2)** | $\text{MSE} + \alpha \sum w_j^2$ | Co đều mọi trọng số về nhỏ gần `0`, chống đa cộng tuyến cực tốt |
| **Lasso (L1)** | $\text{MSE} + \alpha \sum \|w_j\|$ | Ép hẳn trọng số cột vô ích về **đúng `0`** (tự chọn đặc trưng!) |
| **Logistic `C`** | Ngược chiều với `alpha`! | **`C` càng nhỏ → phạt càng MẠNH** (`C ≈ 1 / alpha`) |

## 2. Ví dụ số dễ nhớ vì sao Ridge chọn model gọn hơn

Xét hai phương án **A** và **B** cùng trên tập Train:
- **Phương án A:** `MSE = 1`, tổng bình phương hệ số $\sum w_j^2 = 100$ (trọng số rất lớn).
- **Phương án B:** `MSE = 2`, tổng bình phương hệ số $\sum w_j^2 = 4$ (trọng số gọn).

| Độ phạt $\alpha$ | Mục tiêu của A (`MSE + α·100`) | Mục tiêu của B (`MSE + α·4`) | Bên được chọn |
| :---: | ---: | ---: | :---: |
| **`α = 0`** *(không phạt)* | `1 + 0 = 1.0` | `2 + 0 = 2.0` | **A** |
| **`α = 0.1`** *(Ridge)* | `1 + 10 = 11.0` | `2 + 0.4 = 2.4` | **B** *(dù MSE train nhỉnh hơn!)* |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge

X = np.array([[1.0, 100.0], [2.0, 201.0], [3.0, 299.0], [4.0, 402.0]])
y = np.array([3.0, 5.2, 6.9, 9.1])

# Bắt buộc có StandardScaler trong Pipeline vì penalty tác động trực tiếp lên độ lớn hệ số!
for alpha in [0.0, 0.1, 10.0]:
    pipe = make_pipeline(StandardScaler(), Ridge(alpha=alpha)).fit(X, y)
    coefs = pipe.named_steps["ridge"].coef_
    print(f"alpha={alpha:<4} -> coefs={np.round(coefs, 3)} | sum(w^2)={np.sum(coefs**2):.3f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Quên chuẩn hóa (`StandardScaler`) trước Ridge/Lasso:** Đổi cột chiều dài từ `mét` sang `cm` làm hệ số $w$ nhỏ đi 100 lần → mức phạt $\alpha w^2$ giảm đi **10.000 lần** làm thay đổi hoàn toàn bài toán! Luôn đặt `StandardScaler` ngay trước Ridge/Lasso trong `Pipeline`.
- **Nhầm chiều `C` của `LogisticRegression` với `alpha` của `Ridge`:** Tăng `alpha` = phạt mạnh hơn, còn tăng `C` = phạt **nhẹ** đi!

## Tự làm

**03.04A.** Với hai phương án ở trên nhưng `alpha=0`, phương án nào có mục tiêu thấp hơn?

**03.04B.** Nếu scale một cột từ `mét` sang `cm` mà giữ nguyên penalty, có nên mặc định bài toán regularization không đổi không?

> **Mẹo kiểm nhanh:** Câu A nhìn ngay dòng `α = 0` trong bảng Mục 2; câu B đối chiếu cạm bẫy đầu tiên ở Mục 4.

[Lời giải: tìm mã 03.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hiểu trực giác phạt trọng số của Ridge (L2) vs Lasso (L1), nhớ bắt buộc chuẩn hóa đầu vào trước khi regularize và chọn `alpha` bằng Cross-Validation.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/03-multiple-features-and-residuals.md) · [Bài tiếp](../../03-regression/lessons/05-regression-metrics.md)
