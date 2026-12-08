# Phần 03 — Thống kê

Cần biết trung bình bằng tổng chia số lượng, bình phương và norm/dot. Chưa cần đạo hàm.

## Thứ tự học

| Bài | Câu hỏi cần trả lời |
| --- | --- |
| 01 | [Mô tả dữ liệu: trung tâm và hình dạng phân bố](lessons/01-center-and-distribution.md) |
| 02 | [Phương sai và độ lệch chuẩn: mức phân tán](lessons/02-variance-and-standard-deviation.md) |
| 03 | [Tổng thể, mẫu và vì sao có chia n−1](lessons/03-sampling-and-estimation.md) |
| 04 | [Tương quan: đo xu hướng tuyến tính, không chứng minh nguyên nhân](lessons/04-correlation.md) |
| 05 | [Chuẩn hóa: fit trên train, áp dụng lại lúc dự đoán](lessons/05-standardization.md) |

Mỗi bài chỉ tập trung một cụm ý, có ví dụ tính đủ các bước và hai câu luyện. Đọc, tự tính, đối chiếu đáp án rồi mới chuyển bài. Không cần học xong cả phần trong một buổi.

## Mốc đủ để áp dụng

Khảo sát được một cột, phân biệt mô tả/ước lượng, tính Pearson và transform bằng thống kê train.

Điểm kiểm tra code không thay thế phần giải thích. Với mỗi phép tính, nêu thêm đầu vào có ý nghĩa gì, kết quả được dùng ở đâu và một trường hợp cần từ chối hoặc đổi giả định.

## Thực hành và kiểm tra

Chạy `python 03-statistics/example.py`, rồi viết bốn hàm trong `exercises.py`. Kiểm tra bằng `python check_exercises.py --module 03`.

Chạy `python 03-statistics/case_study.py` để thấy mean/std được fit trên ba ngày train rồi dùng lại cho ngày mới. Đây là thử nghiệm tiền xử lý riêng; không đưa vector đã chuẩn hóa vào bộ trọng số dành cho dữ liệu thô.

## Bài tính tay và đọc sâu

Làm hai câu ở cuối từng bài hoặc dùng [sổ bài luyện](../WORKBOOK.md). Chỉ mở [lời giải](../WORKBOOK_ANSWERS.md) sau khi thử. Các ghi chú dài ở [notes](../notes/README.md) là phần đọc sau, không phải điều kiện trước ví dụ đầu.

[Phần tiếp](../04-probability/README.md)

[Mục lục chặng toán](../README.md)
