# Bài 03.02 — Phương sai và độ lệch chuẩn: mức phân tán

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Để đo xem dữ liệu **tụ sát hay tản rộng** quanh trung bình, nếu lấy từng phần tử trừ đi trung bình rồi cộng lại thì các số âm dương luôn **triệt tiêu nhau thành `0`** (`-2 + 0 + 2 = 0`).

Cách giải quyết gọn đẹp: **bình phương từng độ lệch** → lấy trung bình ra **Phương sai (Variance)** → lấy căn bậc hai để quay về **đơn vị gốc** ra **Độ lệch chuẩn (Standard Deviation — $\sigma$)**:

$$
v = \frac{1}{n}\sum_{i=1}^{n}(x_i - \bar{x})^2, \qquad \sigma = \sqrt{v}
$$

- **Trong AI:** Dùng để phát hiện **cột hằng vô ích (`std = 0`)**, làm nền cho **chuẩn hóa Z-score** (bài 03.05), và đo mức lệch bất thường **`+3σ` / `+4σ`** trong **Repo 09 (AIOps Anomaly Detection)**.

## 2. Tính tay từng bước cho `[2, 4, 6]` ($\bar{x} = 4$)

| Giá trị `x_i` | Độ lệch `x_i - 4` | Bình phương `(x_i - 4)²` |
| ---: | ---: | ---: |
| `2` | `-2` | `4` |
| `4` | `0` | `0` |
| `6` | `+2` | `4` |
| **Tổng / Trung bình** | `0` *(triệt tiêu!)* | **Tổng = `8` → Phương sai `v = 8/3 ≈ 2.667`** |

Lấy căn bậc hai: $\sigma = \sqrt{8/3} \approx \mathbf{1.633}$ (cùng đơn vị gốc với `x`, không còn bị bình phương như `phút²`!).

## 3. Quy tắc dịch chuyển & đổi thang đo (nhớ nhanh để kiểm tra lỗi)

| Biến đổi toàn bộ dãy | Mean mới | Phương sai mới | Độ lệch chuẩn `σ` mới |
| --- | --- | --- | --- |
| **Cộng thêm hằng số `c`** (ví dụ `+5`) | Tăng thêm `+c` | **Không đổi** | **Không đổi** |
| **Nhân mọi số với `k`** (ví dụ `×10` hoặc `×(-2)`) | Nhân `k` | Nhân **`k²`** (`×100` hoặc `×4`) | Nhân **`|k|`** (`×10` hoặc `×2`) |

## 4. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([2.0, 4.0, 6.0])
var_x = np.var(x, ddof=0)   # chia n
std_x = np.std(x, ddof=0)
print(f"x = {x} -> mean={np.mean(x)}, var={var_x:.4f}, std={std_x:.4f}")
print("Cộng 5  -> std không đổi :", round(float(np.std(x + 5, ddof=0)), 4))
print("Nhân -2 -> var gấp 4 lần :", round(float(np.var(x * -2, ddof=0)), 4))
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Quên cột hằng (`std = 0`):** Nếu một cột dữ liệu toàn cùng một số (`[4, 4, 4]`), `std = 0` — chia cho `std` lúc chuẩn hóa sẽ sinh `NaN` làm sập pipeline!

## Tự làm

**03.02A.** Tính phương sai chia `n` và `std` của `[1,3,5]`.

**03.02B.** Cộng `100` vào mọi giá trị của `[1,3,5]` có đổi phương sai không? Nhân mọi giá trị với `−2` thì sao?

> **Mẹo kiểm nhanh:** Câu A có `mean = 3`, độ lệch `[-2, 0, +2]` giống hệt ví dụ trên; câu B áp trực tiếp bảng quy tắc dịch chuyển/nhân!

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính được phương sai, độ lệch chuẩn và nhẩm ngay tác động của phép cộng hằng số hay nhân thang đo.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/01-center-and-distribution.md) · [Bài tiếp](../../03-statistics/lessons/03-sampling-and-estimation.md)
