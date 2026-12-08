# Phần 01 — Machine Learning từ đầu

Cần Python cơ bản, đọc được bảng và công thức đường thẳng. Chưa cần biết tên thuật toán.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Machine Learning học điều gì từ dữ liệu?](lessons/01-what-learning-means.md) |
| 02 | [Mẫu, đặc trưng, nhãn và thời điểm quan sát](lessons/02-samples-features-and-targets.md) |
| 03 | [Hồi quy, phân loại và học không giám sát](lessons/03-types-of-learning.md) |
| 04 | [fit, predict, tham số và siêu tham số](lessons/04-fit-predict-and-parameters.md) |
| 05 | [Model đầu tiên với scikit-learn: đọc từng dòng](lessons/05-first-model.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 01-foundations/example.py
python check_exercises.py --module 01
```
Trong `exercises.py`, tự viết: `make_xy`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Nói được dữ liệu nào có trước, model học gì và đọc được fit/predict.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../02-data-and-splitting/README.md)

[Mục lục chặng](../README.md)
