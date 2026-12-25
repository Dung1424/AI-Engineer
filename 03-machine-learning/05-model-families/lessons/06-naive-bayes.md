# Bài 05.06 — Naive Bayes: xác suất và giả định độc lập có điều kiện

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Naive Bayes** áp dụng thẳng **Định lý Bayes** bạn học ở Chặng 2 kèm một giả định táo bạo ("ngây thơ"): *coi các đặc trưng (từ khóa) độc lập với nhau khi đã biết nhãn lớp*.

Nhờ giả định đó, nó tính điểm cho từng lớp cực nhanh bằng cách nhân Prior với từng xác suất từ khóa, rồi **chuẩn hóa chia cho tổng** để ra xác suất:
- Ví dụ lớp 1 có điểm thô `0.08`, lớp 2 có điểm thô `0.016` → tổng = `0.096`.
- Xác suất lớp 1 sau chuẩn hóa = `0.08 / 0.096 = 5/6 ≈` **`0.833` (83.3%)**.

- **Khi nào cực hữu ích?** Làm **baseline phân loại văn bản (spam, phân loại ticket, sắc thái)** chạy chỉ mất vài mili-giây trên hàng chục nghìn tài liệu!

## 2. Chọn đúng biến thể Naive Bayes theo kiểu dữ liệu

| Biến thể `sklearn` | Đầu vào hợp lệ | Không được đưa vào |
| --- | --- | --- |
| **`MultinomialNB`** | Số đếm từ (`CountVectorizer`) hoặc **TF-IDF không âm** (`>= 0`) | **Giá trị âm** (như sau khi `StandardScaler`!) |
| **`GaussianNB`** | Cột số liên tục (giả định phân phối chuẩn) | Văn bản thưa hàng chục nghìn từ |
| **`BernoulliNB`** | Đặc trưng nhị phân `0 / 1` (từ có xuất hiện hay không) | Số đếm lớn chưa nhị phân hóa |

## 3. Chạy thử ngay bằng Python

```python
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

# 1. Chuẩn hóa 2 điểm thô 0.08 và 0.016 thành xác suất
raw = [0.08, 0.016]
print("Xác suất chuẩn hóa:", [round(s / sum(raw), 4) for s in raw])

# 2. Baseline phân loại văn bản cực nhanh bằng MultinomialNB
texts = ["hoàn tiền gấp trừ tiền 2 lần", "lỗi thanh toán bị trừ đúp", "cảm ơn giao hàng nhanh", "sản phẩm dùng rất tốt"]
labels = ["khieu_nai", "khieu_nai", "khen_ngoi", "khen_ngoi"]
clf = make_pipeline(CountVectorizer(), MultinomialNB()).fit(texts, labels)
print("Dự đoán câu mới:", clf.predict(["bị trừ tiền hai lần cần hoàn"])[0])
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Đưa cột đã `StandardScaler` (có số âm) vào `MultinomialNB`:** `scikit-learn` sẽ văng ngay lỗi `ValueError: Negative values in data passed to MultinomialNB`!
- **Tin xác suất `0.9999` của Naive Bayes là đã hiệu chuẩn:** Vì nhân nhiều xác suất giả định độc lập, Naive Bayes xếp hạng khá ổn nhưng xác suất thường bị đẩy dạt về hai cực `0` và `1`.

## Tự làm

**05.06A.** Với các điểm chưa chuẩn hóa `0.08` và `0.016`, xác suất lớp đầu sau chuẩn hóa là bao nhiêu?

**05.06B.** Có nên đưa đặc trưng đếm từ đã `StandardScaler` thành âm vào `MultinomialNB` không?

> **Mẹo kiểm nhanh:** Câu A chia `0.08 / (0.08 + 0.016)`; câu B đối chiếu bảng biến thể ở Mục 2 (`MultinomialNB` yêu cầu dữ liệu không âm).

[Lời giải: tìm mã 05.06](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dựng được baseline phân loại văn bản trong 5 dòng với `MultinomialNB`, biết chọn đúng biến thể và hiểu hạn chế về hiệu chuẩn xác suất.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/05-support-vector-machines.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/01-underfit-and-overfit.md)
