# Bài 04.06 — Kỳ vọng: trung bình theo xác suất

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Kỳ vọng $E[X]$** chính là **trung bình có trọng số theo xác suất** — hay nhìn theo góc Đại số tuyến tính, nó chính là **Dot Product giữa vector xác suất `p` và vector giá trị `v`**!

$$
E[X] = \sum_j p_j v_j, \qquad \operatorname{Var}(X) = \sum_j p_j (v_j - E[X])^2
$$

- **Dùng trực tiếp ngay trong Repo 12 (`face_analyzer.py` — Đo tuổi khuôn mặt!):** Mô hình `age_googlenet.onnx` trả ra **8 xác suất** cho 8 nhóm tuổi (`[1.5, 5, 10, 18, 28.5, 40.5, 50.5, 68]`). Thay vì lấy cứng 1 nhóm, code của bạn tính đúng **Kỳ vọng** `est_age = np.dot(age_probs, ADIENCE_AGE_MIDPOINTS)` để ra tuổi ước lượng mượt mà (`~27.5 tuổi`)!
- **Trong Reinforcement Learning & Loss:** Mục tiêu tối ưu của AI luôn là cực tiểu hóa **Kỳ vọng của hàm Loss** trên phân phối dữ liệu.

## 2. Tính tay từng bước

Giả sử $X$ nhận `0` (xác suất `0.8`) và `1` (xác suất `0.2`):

| Giá trị $v_j$ | Xác suất $p_j$ | Đóng góp kỳ vọng $p_j v_j$ | Đóng góp phương sai $p_j (v_j - 0.2)^2$ |
| ---: | ---: | ---: | ---: |
| `0` | `0.8` | `0.0` | `0.8 × (-0.2)² = 0.032` |
| `1` | `0.2` | `0.2` | `0.2 × (+0.8)² = 0.128` |
| **Tổng** | **`1.0`** | **$E[X] = 0.2$** | **$\operatorname{Var}(X) = 0.16 \Rightarrow \sigma = 0.4$** |

> **Lưu ý:** $X$ không bao giờ nhận đúng số `0.2` trong 1 lần thử (nó chỉ ra `0` hoặc `1`), nhưng nếu lặp lại hàng nghìn lần thì trung bình thực nghiệm sẽ hội tụ quanh `0.2`.

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

# 1. Ví dụ kỳ vọng & phương sai cơ bản
v = np.array([0.0, 1.0])
p = np.array([0.8, 0.2])
exp_x = float(p @ v)
var_x = float(p @ ((v - exp_x) ** 2))
print(f"E[X] = {exp_x:.2f} | Var(X) = {var_x:.3f} | Std = {np.sqrt(var_x):.2f}")

# 2. Ví dụ thực tế Repo 12: ước lượng tuổi mượt từ xác suất 4 nhóm tuổi
age_midpoints = np.array([10.0, 18.0, 28.5, 40.5])
age_probs = np.array([0.05, 0.25, 0.55, 0.15])
print(f"Tuổi kỳ vọng ước lượng = {float(age_probs @ age_midpoints):.1f} tuổi")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Nhầm kỳ vọng với giá trị hay xuất hiện nhất (Mode):** Nếu `90%` nhận `0` và `10%` nhận `10`, giá trị phổ biến nhất là `0` nhưng kỳ vọng là `1.0`.
- **Nhầm tham số phân phối với thống kê mẫu nhỏ:** Một mẫu 2 lần rút `[0, 0]` có `mean = 0` nhưng kỳ vọng của nguồn sinh vẫn có thể bằng `1.0`.

## Tự làm

**04.06A.** `X` nhận `0`, `10` với xác suất `0.9`, `0.1`. Tính kỳ vọng và giá trị thường gặp nhất.

**04.06B.** `X` nhận `1` hoặc `3` đồng xác suất. Tính kỳ vọng, variance và std.

> **Mẹo kiểm nhanh:** Câu A: `0×0.9 + 10×0.1`; câu B: hai xác suất đều là `0.5`, kỳ vọng nằm ngay chính giữa `1` và `3`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính nhanh kỳ vọng & phương sai bằng phép `p @ v` và hiểu ứng dụng thực tế từ ước lượng tuổi đến hàm Loss trung bình.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/05-random-variables-and-distributions.md) · [Bài tiếp](../../05-calculus/lessons/01-rates-and-limits.md)
