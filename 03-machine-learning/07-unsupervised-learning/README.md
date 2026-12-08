# Phần 07 — Học không giám sát

Cần vector/khoảng cách/scale. Có thể quay lại sau khi hoàn thành supervised project ở phần 08.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [KMeans: gán cụm rồi cập nhật tâm](lessons/01-kmeans.md) |
| 02 | [DBSCAN: nhóm theo mật độ và điểm nhiễu](lessons/02-dbscan.md) |
| 03 | [PCA: nén theo hướng biến thiên](lessons/03-pca.md) |
| 04 | [Bất thường: khác biệt theo model, chưa chắc là lỗi](lessons/04-anomaly-detection.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 07-unsupervised-learning/example.py
python check_exercises.py --module 07
```
Trong `exercises.py`, tự viết: `assign_clusters, project_points`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Làm một lượt KMeans, hiểu density/PCA/anomaly và biết chúng chưa tự có nhãn nghiệp vụ đúng.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../08-project-and-api/README.md)

[Mục lục chặng](../README.md)
