# Bài 01.01 — Từ Machine Learning sang Deep Learning

## 1. Deep Learning khác gì với Machine Learning ở Chặng 3?

Ở Chặng 3, bạn phải tự tay thiết kế đặc trưng (feature engineering): tách cột `response_minutes`, tính tỷ lệ SLA, mã hóa TF-IDF rồi đưa vào Logistic Regression hay Random Forest. Cách đó rất mạnh với **dữ liệu bảng (tabular)**, nhưng lại bó tay khi đầu vào là **ảnh (hàng nghìn pixel), âm thanh, hay văn bản dài**.

**Deep Learning** giải quyết bằng cách xếp nhiều lớp phép tính nối tiếp nhau để mô hình **tự học tầng đặc trưng (representation learning)** từ thô đến tinh:

```mermaid
flowchart LR
    A["Ảnh pixel thô<br/>(8×8 hoặc 224×224)"] --> B["Lớp đầu:<br/>Học cạnh, góc, độ sáng"]
    B --> C["Lớp giữa:<br/>Học nét cong, hình khối"]
    C --> D["Lớp cuối:<br/>Nhận diện chữ số / vật thể"]
```

| Tiêu chí | Machine Learning truyền thống | Deep Learning (Mạng nơ-ron) |
| --- | --- | --- |
| Dữ liệu mạnh nhất | Dữ liệu bảng (CSV, SQL) ít–vừa | Ảnh, âm thanh, video, văn bản, chuỗi lớn |
| Thiết kế đặc trưng | Kỹ sư làm thủ công nhiều | Mạng tự học đặc trưng phân tầng |
| Khối xây dựng | Cây quyết định, mô hình tuyến tính | Các lớp tuyến tính + **hàm kích hoạt phi tuyến (activation)** |
| Kỷ luật đánh giá | Chia Train / Val / Test, so baseline | **Giữ nguyên 100%!** Tuyệt đối KHÔNG được bỏ qua chia Train/Test |

## 2. Tại sao ghép hai lớp tuyến tính KHÔNG có activation vẫn chỉ là 1 lớp?

Giả sử lớp 1 tính $h = W_1 x + b_1$, lớp 2 tính $y = W_2 h + b_2$ (không có activation ở giữa). Thay $h$ vào $y$:

$$y = W_2(W_1 x + b_1) + b_2 = (W_2 W_1)x + (W_2 b_1 + b_2) = W_{\text{eff}} x + b_{\text{eff}}$$

Dù bạn xếp **100 lớp tuyến tính** liên tiếp mà thiếu activation phi tuyến (như `ReLU`), cả mạng sụp gọn lại thành **đúng 1 phép biến đổi tuyến tính duy nhất** — không bao giờ học được các đường cong hay bài toán phi tuyến như `XOR`!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy trực tiếp tích hai ma trận tuyến tính tương đương hoàn toàn với một lớp tuyến tính duy nhất:

```python
import numpy as np

x = np.array([1.0, 2.0])
W1 = np.array([[2.0, -1.0], [0.5, 1.5]])
b1 = np.array([0.5, -0.5])
W2 = np.array([[1.0, 2.0]])
b2 = np.array([0.2])

# Hai lớp tuyến tính nối tiếp KHÔNG có activation
h = W1 @ x + b1
y_two_layers = W2 @ h + b2

# Gộp thành 1 lớp tuyến tính duy nhất
W_eff = W2 @ W1
b_eff = W2 @ b1 + b2
y_one_layer = W_eff @ x + b_eff

print("Đầu ra 2 lớp tuyến tính:", y_two_layers)
print("Đầu ra 1 lớp gộp lại:   ", y_one_layer)
print("Sai khác tối đa:", np.max(np.abs(y_two_layers - y_one_layer)))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Mạng YOLO, YuNet và HSEmotion đều tự trích xuất đặc trưng từ ảnh pixel thô thay vì bắt kỹ sư tự đo tọa độ mắt, miệng bằng tay.
- **Vẫn phải so với Baseline:** Trong project cuối Chặng 4, ta vẫn chạy một **Logistic Regression baseline** trên ảnh chữ số 8×8 để kiểm chứng CNN thực sự mang lại giá trị đo được.

## 5. Lỗi hay gặp ngoài thực tế

- **Ngộ nhận "Deep Learning hiện đại nên khỏi cần chia Train/Val/Test":** Mạng nơ-ron có hàng triệu tham số nên **dễ học thuộc lòng (overfit) gấp nhiều lần** mô hình ML truyền thống. Bỏ qua tập Validation/Test là tự đánh lừa mình.
- **Dùng mạng sâu cho bảng CSV 500 dòng:** Với dữ liệu bảng nhỏ, Logistic Regression hoặc Gradient Boosting thường vừa nhanh hơn, vừa chính xác hơn, vừa dễ giải thích hơn.

## 6. Tự kiểm tra

**01.01A.** Deep Learning có bỏ qua bước chia train/test được không?

**01.01B.** Ghép hai lớp tuyến tính liên tiếp không có activation có tự tạo quan hệ phi tuyến không?

---

**Đáp án ngắn:**

- **01.01A:** **Không.** Kỷ luật tách `train / validation / test` giữ nguyên hoàn toàn trong Deep Learning (thậm chí càng quan trọng hơn vì mạng nơ-ron rất dễ overfit).
- **01.01B:** **Không.** Hợp của hai phép biến đổi tuyến tính $W_2(W_1 x + b_1) + b_2$ vẫn chỉ là một phép biến đổi tuyến tính $W_{\text{eff}} x + b_{\text{eff}}$; bắt buộc phải có activation phi tuyến ở giữa.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/02-one-neuron.md)
