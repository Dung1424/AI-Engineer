# Bài 06.04 — Fit, đánh giá và inference là ba công việc

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một sai lầm rất phổ biến khi mới làm AI là gom chung huấn luyện với đánh giá. Thực tế sản phẩm AI (như **Repo 09** & **Repo 12**) tách rạch ròi **3 giai đoạn** và **3 phần dữ liệu**:

```mermaid
flowchart LR
    TR["Train (Học)"] -->|"Tính gradient & cập nhật w, b"| VAL["Validation (Chấm để chọn cấu hình)"]
    VAL -->|"Chốt 1 model duy nhất"| TEST["Test (Thi thật 1 lần — giữ kín!)"]
    TEST -->|"Đạt chuẩn → đóng băng w, b"| INF["Inference (Chạy phục vụ khách, KHÔNG cần nhãn y)"]
```

| Giai đoạn | Cần nhãn thật `y`? | Có cập nhật `w, b`? | Vai trò |
| --- | :---: | :---: | --- |
| **Train (Fit)** | Có | **Có** | Tính gradient và điều chỉnh tham số |
| **Validation** | Có | Không | So sánh các lựa chọn (learning rate, loại model, đặc trưng) |
| **Test** | Có | Không | Đánh giá khách quan cuối cùng **sau khi đã chốt model** |
| **Inference (Production)** | **Không** | **Không** | Chạy công thức cố định dự đoán cho đầu vào mới |

## 2. Đọc số liệu thật từ một vòng fit tuyến tính

Fit model chỉ dùng 1 đặc trưng (số bàn) trên train `[(1,3), (2,5), (3,8)]` → hệ số hội tụ về `w ≈ 2.5, b ≈ 0.333`:
- **Train MSE:** `≈ 0.056` (3 điểm không thẳng hàng tuyệt đối nên MSE > 0 là hoàn toàn bình thường!).
- **Validation (`x=4, y=10`):** dự đoán `10.333` → `MSE ≈ 0.111`.
- **Test (`x=[5,6], y=[13,15]`):** dự đoán `[12.833, 15.333]` → `MSE ≈ 0.069`.
- **Inference ngày mới (`x=7`, chưa có `y`):** dự đoán `2.5 × 7 + 1/3 ≈ 17.833` suất — **không tính gradient, không sửa `w, b`**!

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

w, b = 2.5, 1.0 / 3.0  # Tham số đã đóng băng sau khi fit

def predict(x: np.ndarray) -> np.ndarray:
    return w * x + b

def mse(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((predict(x) - y) ** 2))

print("Train MSE:", round(mse(np.array([1, 2, 3]), np.array([3, 5, 8])), 4))
print("Val   MSE:", round(mse(np.array([4]), np.array([10])), 4))
print("Test  MSE:", round(mse(np.array([5, 6]), np.array([13, 15])), 4))
print("Inference (x=7, chưa biết y):", round(float(predict(np.array([7.0]))[0]), 3))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Dùng dữ liệu chuỗi thời gian mà trộn ngẫu nhiên (shuffle):** Sẽ làm dữ liệu ngày mai lọt vào train để dự đoán ngày hôm qua — trong **Repo 09** ta luôn chia theo thứ tự thời gian có khoảng bỏ cách (*purged split*).
- **Chạy thêm bước học mà vẫn không giảm lỗi:** Nếu model chỉ nhận mỗi cột `số bàn` mà không có cột `số đơn giao`, tăng từ `800` lên `80.000` bước cũng không bao giờ giúp nó thấy thông tin thiếu!

## Tự làm

**06.04A.** Model `y_hat=2.5x+1/3` nhận `x=4` khi chưa có `y`. Có dự đoán được không, có tính được loss không?

**06.04B.** Nếu dùng nhãn test để cập nhật gradient dù chỉ một bước, test còn được giữ riêng như ban đầu không?

> **Mẹo kiểm nhanh:** Câu A đối chiếu bảng 4 giai đoạn ở Mục 1; câu B nhớ nguyên tắc **"tập Test là đề thi thật — đã nhìn đáp án để học thì không còn là đề thi độc lập nữa"**.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân tách rạch ròi Train / Validation / Test / Inference và biết khi nào cần thêm đặc trưng/sửa dữ liệu thay vì chỉ tăng số bước train.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/03-training-loop.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/05-capstone-and-readiness.md)
