# Bài 01.05 — Lũy thừa, căn và log: phép tính thuận và phép tính ngược

> **Kéo thanh trượt xác suất `p` ở khung Mô phỏng phía trên** để nhìn đường cong `-log(p)` vọt thẳng lên trời khi AI đoán sai mà lại tự tin!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Lũy thừa, căn bậc hai và logarit là **3 công cụ xuất hiện trong hầu hết mọi file code AI**:

| Phép toán | Câu hỏi nó trả lời | Xuất hiện ở đâu trong AI? |
| --- | --- | --- |
| **Lũy thừa (`aⁿ`, `1e-3`)** | Nhân lặp bao nhiêu lần? | Ghi learning rate (`1e-3 = 0.001`), hàm `exp(z)` trong **Softmax** (Repo 04, Repo 12, LLM) |
| **Căn bậc hai (`√x`)** | Số dương nào bình phương ra `x`? | Đổi phương sai về **độ lệch chuẩn `σ`** (Repo 09) và tính **độ dài vector (Norm)** (Repo 02, 05) |
| **Logarit (`log`, `ln`)** | Phải lấy mũ bao nhiêu để ra số này? | Hàm mất mát **Cross-Entropy `-ln(p)`** của phân loại & LLM, đổi phép nhân xác suất thành phép cộng |

## 2. Ba quy tắc cốt lõi nhớ là dùng được ngay

1. **Lũy thừa âm & ký hiệu khoa học:**
   - $a^0 = 1$ (với $a \neq 0$) và $a^{-n} = \frac{1}{a^n}$.
   - Trong Python/PyTorch, `1e-3` nghĩa là $10^{-3} = 0.001$ (không phải số $e$ trừ $3$!).
   - Cẩn thận dấu ngoặc: `(-3) ** 2 = 9`, còn `-3 ** 2 = -9`.
2. **Căn bậc hai không âm vs Nghiệm phương trình:**
   - $\sqrt{25} = 5$ (chỉ lấy giá trị không âm), còn phương trình $x^2 = 25$ có **hai nghiệm** $x = \pm 5$.
3. **Logarit (`ln` và `exp` làm ngược nhau):**
   - $\log_2(8) = 3$ vì $2^3 = 8$; $\ln(e^t) = t$ và $e^{\ln(x)} = x$ (yêu cầu $x > 0$).
   - **Siêu năng lực của log:** $\ln(a \cdot b) = \ln(a) + \ln(b)$ — trong AI, khi nhân 100 xác suất nhỏ (`0.1 × 0.1 × ...`) máy tính sẽ bị tụt về `0` (*underflow*), chuyển sang `log` biến thành phép cộng nên cực kỳ ổn định số học!

## 3. Chạy thử ngay bằng Python

```python
import math

print("Learning rate 1e-3 =", 1e-3, "| (-3)**2 =", (-3) ** 2, "| -3**2 =", -3 ** 2)
print("sqrt(25) =", math.sqrt(25), "| log2(8) =", math.log2(8))

# Xem hàm phạt -ln(p) dùng trong phân loại & LLM
for p in [0.95, 0.50, 0.10, 0.01]:
    print(f"Xác suất đoán đúng p={p:4.2f} -> điểm phạt -ln(p) = {-math.log(p):.3f}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Đưa `p = 0` vào `math.log(p)`:** `log(0)` không xác định (`-∞`) và làm sập quá trình huấn luyện thành `NaN`! Trong code AI thật luôn kẹp tối thiểu `math.log(max(p, 1e-9))`.
- **Quên cơ số log:** `math.log(x)` trong Python là **log tự nhiên `ln`** (cơ số $e \approx 2.718$), còn cơ số 2 hay 10 phải gọi rõ `math.log2`, `math.log10`.

## Tự làm

**01.05A.** Tính `3²`, `√81`, `10⁻²`, `log₂(16)` và `ln(exp(2))`.

**01.05B.** Phân biệt `√36` với các nghiệm của `x²=36`. Có tính log của `−1` trong phạm vi số thực không?

> **Mẹo kiểm nhanh:** Câu A chỉ cần hỏi ngược *"mấy mũ mấy ra số đó?"* (`2⁴ = 16`); câu B nhớ miền xác định của `log` là số **dương lớn hơn 0**.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc hiểu nhanh `1e-3`, biết `sqrt` đưa đơn vị bình phương về đơn vị gốc và giải thích được vì sao `-ln(p)` phạt nặng khi `p` nhỏ.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/04-functions-and-graphs.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/06-sums-and-indices.md)
