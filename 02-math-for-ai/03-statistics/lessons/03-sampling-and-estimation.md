# Bài 03.03 — Tổng thể, mẫu và vì sao có chia n−1

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một câu hỏi kinh điển khiến nhiều người học bối rối: *"Vì sao NumPy `np.var` mặc định chia `n` (`ddof=0`), còn pandas `.var()` mặc định chia `n-1` (`ddof=1`)?"*

| Cách chia | Khi nào dùng? | Ý nghĩa |
| --- | --- | --- |
| **Chia `n` (`ddof=0`)** | Mô tả chính tập số đang cầm trên tay | Tính đúng phương sai của chính bộ dữ liệu đó |
| **Chia `n - 1` (`ddof=1`)** | Dùng **mẫu nhỏ** để ước lượng phương sai của **tổng thể lớn chưa biết** | Bù lại việc trung bình mẫu $\bar{x}$ bám quá sát mẫu nhỏ làm độ phân tán bị nhìn thấp đi |

## 2. Kiểm chứng tận mắt bằng 4 mẫu từ tổng thể `{0, 2}`

Tổng thể chỉ có 2 số đồng khả năng là `0` và `2` → trung bình thật = `1`, phương sai thật = **`1.0`**. Rút ngẫu nhiên 2 lần độc lập tạo đúng 4 khả năng:

| Mẫu rút được | Mean mẫu | Tổng bình phương lệch | Chia `n = 2` | Chia `n - 1 = 1` |
| --- | ---: | ---: | ---: | ---: |
| `[0, 0]` | `0` | `0` | `0.0` | `0.0` |
| `[0, 2]` | `1` | `2` | `1.0` | `2.0` |
| `[2, 0]` | `1` | `2` | `1.0` | `2.0` |
| `[2, 2]` | `2` | `0` | `0.0` | `0.0` |
| **Trung bình 4 lần rút** | | | **`0.5`** *(bị thiếu 1 nửa!)* | **`1.0`** *(khớp tổng thể!)* |

> **Điều cần nhớ:** "Không lệch" nghĩa là **trung bình qua nhiều lần lấy mẫu** sẽ khớp phương sai thật (`1.0`), chứ không bảo đảm từng mẫu đơn lẻ nào cũng đúng y hệt (mẫu `[0, 2]` chia `n-1` ra `2.0`).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

samples = [[0, 0], [0, 2], [2, 0], [2, 2]]
v_n = [np.var(s, ddof=0) for s in samples]
v_n1 = [np.var(s, ddof=1) for s in samples]
print("Chia n   từng mẫu:", v_n, "-> trung bình =", np.mean(v_n))
print("Chia n-1 từng mẫu:", v_n1, "-> trung bình =", np.mean(v_n1))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Lấy mẫu bị lệch (Selection Bias):** Nếu hệ thống log chỉ lưu các request thành công và bỏ qua request lỗi, dù bạn tăng mẫu lên 1 triệu dòng và chia `n-1` thì ước lượng vẫn sai hoàn toàn!
- **Mẫu chỉ có 1 phần tử (`n = 1`):** `ddof=1` sẽ chia cho `n - 1 = 0` và trả `NaN`.

## Tự làm

**03.03A.** Tính phương sai chia `n` và `n−1` cho `[2,4]`.

**03.03B.** Một mẫu `[0,0]` lấy từ tổng thể `{0,2}` cho phương sai `0` theo cả hai cách. Có thể kết luận tổng thể không biến thiên không?

> **Mẹo kiểm nhanh:** Câu A có `mean = 3`, tổng bình phương độ lệch = `(-1)² + 1² = 2`, lần lượt chia `2` và chia `1`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rõ `ddof=0` vs `ddof=1`, hiểu vì sao cần chia `n-1` khi ước lượng từ mẫu và nhận ra rủi ro mẫu chọn lệch.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/02-variance-and-standard-deviation.md) · [Bài tiếp](../../03-statistics/lessons/04-correlation.md)
