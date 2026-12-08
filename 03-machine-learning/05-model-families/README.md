# Phần 05 — Các họ model phổ biến

Học chắc cây và forest trước. Boosting, KNN, SVM, Naive Bayes cần hiểu điều kiện dùng và một ví dụ; chưa cần chứng minh mọi thuật toán.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Cây quyết định: chia dữ liệu bằng những câu hỏi](lessons/01-decision-trees.md) |
| 02 | [Random Forest: nhiều cây và giảm phụ thuộc một lần học](lessons/02-random-forests.md) |
| 03 | [Boosting: các model sau sửa phần model trước còn thiếu](lessons/03-gradient-boosting.md) |
| 04 | [KNN: dự đoán từ các hàng gần nhất](lessons/04-nearest-neighbors.md) |
| 05 | [SVM: ranh giới và khoảng cách biên](lessons/05-support-vector-machines.md) |
| 06 | [Naive Bayes: xác suất và giả định độc lập có điều kiện](lessons/06-naive-bayes.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Bắt đầu thử model nào

Baseline luôn đứng trước bảng này. Đây là các ứng viên để đo trên dữ liệu của bạn, không phải thứ hạng model tốt nhất.

| Tình huống | Ứng viên dễ bắt đầu | Điều cần xem trước khi dùng |
| --- | --- | --- |
| Dự đoán một lượng số từ dữ liệu bảng. | Linear regression hoặc Ridge. | Quan hệ có gần tuyến tính, đơn vị lỗi, residual và vùng ngoài train. |
| Phân loại bảng, cần score và mốc so đơn giản. | Logistic regression. | Điền thiếu, scale, one-hot, lớp dương và threshold. |
| Muốn đọc một chuỗi điều kiện. | Cây có giới hạn độ sâu. | Lá ít mẫu và overfit; điều kiện dự đoán không chứng minh nhân quả. |
| Nghi có tương tác/quan hệ phi tuyến trong bảng. | So thêm forest hoặc boosting. | CV, độ phức tạp, dữ liệu thiếu và chi phí fit/predict. |
| Có thước đo “gần nhau” phù hợp, dữ liệu vừa phải. | KNN hoặc SVM tùy bài toán. | Scale, số chiều, thời gian suy luận và cách tạo score/xác suất. |
| Văn bản đã biểu diễn thành tần suất/đếm từ. | Multinomial Naive Bayes làm mốc so. | Đặc trưng không âm, smoothing và giả định phân phối. |

Nếu hai ứng viên có chất lượng gần nhau trên dữ liệu phát triển, cân nhắc độ đơn giản, độ trễ và khả năng vận hành. Chốt quy tắc lựa chọn trước lần đánh giá test cuối.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 05-model-families/example.py
python check_exercises.py --module 05
```
Trong `exercises.py`, tự viết: `gini, majority_vote`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Giải thích cách một model tạo prediction, cấu hình cần chọn và điều kiện đầu vào.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../06-validation-and-tuning/README.md)

[Mục lục chặng](../README.md)
