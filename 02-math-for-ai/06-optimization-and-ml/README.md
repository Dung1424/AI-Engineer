# Phần 06 — Tối ưu và nối với Machine Learning

Cần đọc được vector, ma trận, thống kê cơ bản và gradient. Nếu vướng đạo hàm, quay lại phần 05 trước khi viết vòng học.

## Thứ tự học

| Bài | Câu hỏi cần trả lời |
| --- | --- |
| 01 | [Loss: chọn cách đo sai sau khi đã hiểu hàm số](lessons/01-loss-functions.md) |
| 02 | [Một bước học: vì sao trừ gradient](lessons/02-gradient-descent-step.md) |
| 03 | [Ghép các bước thành vòng huấn luyện](lessons/03-training-loop.md) |
| 04 | [Fit, đánh giá và inference là ba công việc](lessons/04-evaluation-and-inference.md) |
| 05 | [Bài tổng hợp và mốc đủ để đi tiếp](lessons/05-capstone-and-readiness.md) |

Mỗi bài chỉ tập trung một cụm ý, có ví dụ tính đủ các bước và hai câu luyện. Đọc, tự tính, đối chiếu đáp án rồi mới chuyển bài. Không cần học xong cả phần trong một buổi.

## Mốc đủ để áp dụng

Tự viết vòng học, phân biệt fit/đánh giá/inference, đọc lỗi và biết giới hạn của bộ dữ liệu minh họa.

Điểm kiểm tra code không thay thế phần giải thích. Với mỗi phép tính, nêu thêm đầu vào có ý nghĩa gì, kết quả được dùng ở đâu và một trường hợp cần từ chối hoặc đổi giả định.

## Thực hành và kiểm tra

Chạy `python 06-optimization-and-ml/loss_example.py` để đối chiếu metric. Viết các hàm trong `loss_exercises.py` và `exercises.py`; kiểm tra cả hai nhóm bằng `python check_exercises.py --module 06`.

Sau khi tự viết, chạy `python 06-optimization-and-ml/run.py`. Ban đầu sẽ báo CHƯA XONG. Thêm `--source solutions` chỉ để đối chiếu tham khảo. Runner xuất `report.json`, hai CSV và hai PNG trong `outputs/linear-regression/`.

`python 06-optimization-and-ml/loss_case_study.py` chấm hai quy tắc suất ăn; `python 06-optimization-and-ml/case_study.py` minh họa cả fit, validation/test và dự đoán ngày mới. Hai chương trình dùng số đếm thô, không nạp thống kê chuẩn hóa ở phần 03.

## Bài tính tay và đọc sâu

Làm hai câu ở cuối từng bài hoặc dùng [sổ bài luyện](../WORKBOOK.md). Chỉ mở [lời giải](../WORKBOOK_ANSWERS.md) sau khi thử. Các ghi chú dài ở [notes](../notes/README.md) là phần đọc sau, không phải điều kiện trước ví dụ đầu.

[Chặng tiếp: Machine Learning](../../03-machine-learning/README.md)

[Mục lục chặng toán](../README.md)
