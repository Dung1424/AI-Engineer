# Bài 07.04 — Đọc loss, confusion matrix và từng ảnh sai

## 1. Đọc đúng Ma trận nhầm lẫn 10×10 (Confusion Matrix)

Với bài toán 10 chữ số, con số `Test Accuracy = 97%` chỉ cho biết tổng quan; muốn biết mô hình hay nhầm chữ số nào với chữ số nào, bạn phải đọc **Ma trận nhầm lẫn (Confusion Matrix)**:

- **Hàng (`row`)** = **Nhãn thật (`y_true`)**
- **Cột (`col`)** = **Nhãn mô hình dự đoán (`y_pred`)**

Vì vậy, **ô ở hàng `8`, cột `3`** cho biết: **số lượng ảnh thực sự là chữ số `8` nhưng bị mô hình đoán nhầm thành chữ số `3`!** (Còn các ô nằm trên đường chéo chính `row == col` là số ảnh đoán đúng của từng chữ số).

| `y_true \ y_pred` | Đoán `3` | Đoán `8` | Ý nghĩa đọc nhanh |
| --- | ---: | ---: | --- |
| **Thật là `3`** | 35 (đúng) | 1 (nhầm `3 → 8`) | Mô hình nhận số `3` khá tốt |
| **Thật là `8`** | **4 (nhầm `8 → 3`)** | 31 (đúng) | **Hàng 8, cột 3 = 4:** 4 ảnh số `8` bị đoán nhầm thành `3`! |

## 2. Tư duy thống kê khi so sánh CNN với Baseline Logistic Regression

Giả sử trên tập Test gồm ~360 ảnh chữ số:
- Baseline Logistic Regression đúng `347 / 360` ảnh (`96.4%`).
- TinyCNN đúng `348 / 360` ảnh (`96.7%`) — tức **chỉ đúng thêm đúng 1 ảnh!**

**Đừng bao giờ vội kết luận "Mọi CNN đều tốt hơn Logistic Regression" chỉ vì hơn 1 ảnh trên một tập Test nhỏ!**
- Chênh lệch 1 ảnh trên 360 ảnh hoàn toàn nằm trong **nhiễu ngẫu nhiên** (đổi `random_state` hoặc đổi split khác, kết quả có thể đảo chiều ngay).
- Hơn nữa, kết quả trên bộ chữ số `8×8` nhỏ không cho phép khái quát hóa cho *mọi* bài toán hay *mọi* kiến trúc CNN (nhớ nguyên tắc "không có mô hình nào thắng mọi bài toán" từ Chặng 3).

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để dựng nhanh Confusion Matrix bằng `scikit-learn`, đọc chính xác ô hàng `8` cột `3` và in ra các ca nhầm lẫn nổi bật nhất:

```python
import numpy as np
from sklearn.metrics import confusion_matrix

# Mô phỏng nhãn thật và dự đoán trên 12 ảnh mẫu
y_true = np.array([8, 8, 8, 8, 8, 3, 3, 3, 5, 5, 9, 9])
y_pred = np.array([3, 3, 8, 8, 8, 3, 3, 8, 5, 3, 9, 8])

cm = confusion_matrix(y_true, y_pred, labels=list(range(10)))
print("Ô hàng 8, cột 3 (ảnh thật là 8, đoán nhầm thành 3):", cm[8, 3])
print("Ô hàng 3, cột 8 (ảnh thật là 3, đoán nhầm thành 8):", cm[3, 8])
print("Độ chính xác trên 12 mẫu:", f"{(y_true == y_pred).mean():.2%}")

# Liệt kê mọi cặp nhầm lẫn (ngoài đường chéo)
print("\nCác cặp nhầm lẫn:")
for true_cls in range(10):
    for pred_cls in range(10):
        if true_cls != pred_cls and cm[true_cls, pred_cls] > 0:
            print(f"  Thật là {true_cls} -> đoán nhầm thành {pred_cls}: {cm[true_cls, pred_cls]} ảnh")
```

## 4. Soi từng ảnh sai bằng mắt (Error Inspection)

Sau khi thấy hàng `8` cột `3` có nhiều ca sai, hãy mở đúng mấy bức ảnh đó lên nhìn bằng mắt:
- Có khi nét bên trái của số `8` quá mờ nên chính mắt người cũng phân vân giữa `8` và `3` → đó là **giới hạn dữ liệu (irreducible noise)** ở độ phân giải 8×8.
- Nếu ảnh rõ mồn một mà mạng vẫn sai → đó là tín hiệu vàng để bổ sung augmentation xoay/dịch nhẹ hoặc điều chỉnh kiến trúc.

## 5. Tự kiểm tra

**07.04A.** Ô confusion matrix hàng 8 cột 3 có ý nghĩa gì?

**07.04B.** CNN đúng thêm một ảnh test có đủ kết luận mọi CNN đều tốt hơn logistic không?

---

**Đáp án ngắn:**

- **07.04A:** Cho biết **số lượng ảnh có nhãn thật là `8` nhưng bị mô hình dự đoán nhầm thành `3`**.
- **07.04B:** **Không.** Hơn đúng 1 ảnh trên một tập test nhỏ nằm trong vùng dao động ngẫu nhiên và chỉ xảy ra trên đúng 1 bộ dữ liệu cụ thể, không đủ căn cứ thống kê hay khái quát để kết luận mọi CNN đều tốt hơn logistic regression.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/03-run-training.md) · [Bài tiếp](../../07-image-project/lessons/05-artifacts-and-reloading.md)
