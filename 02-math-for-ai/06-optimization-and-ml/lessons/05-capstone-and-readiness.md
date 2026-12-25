# Bài 06.05 — Bài tổng hợp và mốc đủ để đi tiếp

## 1. Nhìn lại bức tranh lớn: Bạn đã nắm đủ Toán lõi của toàn bộ AI hiện đại!

Nhiều người nghĩ phải học hết toán cao cấp đại học mới hiểu được Deep Learning và LLM. Nhìn bảng ánh xạ dưới đây, bạn sẽ thấy **mọi khối toán trong 12 Repo AI và Transformer/LLM thực ra chỉ là lắp ghép đúng 6 phần bạn vừa học**:

| Kiến thức Toán Chặng 2 | Xuất hiện trực tiếp ở đâu trong Chặng 3–6 & 12 Repo AI? |
| --- | --- |
| **Dot Product & Cosine** (Phần 02) | Tìm tài liệu giống câu hỏi nhất trong **Repo 02 (RAG)** & **Repo 05 (Semantic Search)** |
| **Ma trận `X @ W + b` & Biến đổi tuyến tính** (Phần 02) | Lớp `nn.Linear` trong PyTorch, **Homography `3×3` đo `km/h` ở Repo 12** |
| **Z-score, Phương sai & Trung vị** (Phần 03) | Chip giải thích lệch chuẩn **`+4.2σ` (Repo 09)**, làm mượt **trung vị tuổi (Repo 12)** |
| **Bayes & Kỳ vọng `p @ v`** (Phần 04) | Giảm báo động giả sự kiện hiếm (té ngã **Repo 12**), tính tuổi kỳ vọng từ xác suất |
| **Chain Rule & Gradient Check** (Phần 05) | Cơ chế **`loss.backward()` (Backpropagation)** huấn luyện mọi mạng Neural |
| **Gradient Descent & Softmax / Cross-Entropy** (Phần 06) | Tối ưu trọng số, phân loại ảnh/cảm xúc và công thức **Self-Attention trong LLM**: $\operatorname{Softmax}\!\left(\frac{QK^T}{\sqrt{d}}\right)V$! |

> **Bí mật của Transformer Attention:** Nhìn công thức $\operatorname{Softmax}(QK^T / \sqrt{d})\,V$ tưởng rất đáng sợ, nhưng tách ra chỉ gồm đúng **3 món bạn vừa làm chủ**: (1) Nhân ma trận Dot Product `Q @ K.T`, (2) Chia căn `sqrt(d)` để giữ phương sai ổn định, (3) Đưa qua `Softmax` ra trọng số xác suất rồi tính kỳ vọng có trọng số với `V`!

## 2. Sản phẩm chốt chặng cần tự hoàn thiện

Mở `06-optimization-and-ml/exercises.py` và tự viết `predict`, `mse`, `fit` bằng NumPy thuần trên `data/linear_samples.csv` (không gọi `sklearn` hay `PyTorch` fit hộ), sau đó chạy:

```bash
cd 02-math-for-ai
python 06-optimization-and-ml/run.py
python check_exercises.py --all
```

Thử thêm 2 thí nghiệm nhỏ rồi tự ghi nhận xét vào `PROGRESS.md`:
1. Đổi `η = 0.005`, `steps = 20` (quá ít bước) so với mặc định `η = 0.05`, `steps = 800`.
2. Chạy `python 06-optimization-and-ml/case_study.py` trên dữ liệu suất ăn để thấy vì sao dữ liệu thực có nhiễu thì `train loss` không bao giờ về đúng `0`.

## 3. Thử nhanh phép tính Self-Attention mini bằng chính kiến thức Chặng 2

```python
import numpy as np

# 3 token biểu diễn bởi vector 2 chiều -> Attention = Softmax(Q @ K.T / sqrt(d)) @ V
Q = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
K = Q.copy()
V = np.array([[10.0, 0.0], [0.0, 20.0], [5.0, 5.0]])

scores = (Q @ K.T) / np.sqrt(Q.shape[1])
shifted = scores - np.max(scores, axis=1, keepdims=True)
weights = np.exp(shifted) / np.sum(np.exp(shifted), axis=1, keepdims=True)
output = weights @ V

print("Trọng số Attention (mỗi hàng tổng = 1):\n", np.round(weights, 3))
print("Đầu ra ngữ cảnh (weights @ V):\n", np.round(output, 2))
```

## 4. Phần mở rộng học sau khi cần (chưa vội học trước)

- **Eigen / SVD / PCA:** mở lại khi làm giảm chiều dữ liệu hoặc nén ma trận (LoRA trong LLM).
- **Khoảng tin cậy & A/B testing:** mở khi làm thống kê đánh giá chuyển đổi sản phẩm.
- **Adam / Momentum / Hessian:** mở sâu hơn ở Chặng 4 (Deep Learning) khi cần tối ưu mạng nhiều lớp.

## Tự làm

**06.05A.** Liệt kê ba bằng chứng cho thấy mình hiểu vòng học thay vì chỉ chạy được một script.

**06.05B.** Nếu cosine trả điểm hợp lệ cho mọi tài liệu, đã đủ kết luận chức năng tìm kiếm tốt chưa? Cần kiểm tra thêm gì?

> **Mẹo kiểm nhanh:** Câu A nghĩ tới 3 năng lực: tự tính tay bước 1, tự kiểm gradient bằng sai phân và dự đoán được điều gì xảy ra khi tăng/giảm `η`; câu B phân biệt **chạy không lỗi** với **trả về đúng tài liệu liên quan**.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hoàn thành `check_exercises.py --all`, giải thích được bản chất vòng học, hiểu đường nối sang Softmax/Attention và sẵn sàng bước sang **Chặng 3 — Machine Learning**!

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/04-evaluation-and-inference.md)
