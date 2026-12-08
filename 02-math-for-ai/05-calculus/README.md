# Phần 05 — Đạo hàm và gradient

Cần đọc đồ thị/hàm hợp, khai triển bình phương và tính dot. Học xong đạo hàm một biến trước khi đi vào hai tham số.

## Thứ tự học

| Bài | Câu hỏi cần trả lời |
| --- | --- |
| 01 | [Đạo hàm bắt đầu từ tốc độ thay đổi](lessons/01-rates-and-limits.md) |
| 02 | [Các quy tắc đạo hàm cơ bản](lessons/02-basic-derivative-rules.md) |
| 03 | [Chain rule: truyền độ nhạy qua các bước](lessons/03-chain-rule.md) |
| 04 | [Đạo hàm riêng và gradient: đang thay đổi cái gì](lessons/04-partial-derivatives-and-gradients.md) |
| 05 | [Kiểm tra gradient bằng một phép tính khác](lessons/05-numerical-gradient-checks.md) |

Mỗi bài chỉ tập trung một cụm ý, có ví dụ tính đủ các bước và hai câu luyện. Đọc, tự tính, đối chiếu đáp án rồi mới chuyển bài. Không cần học xong cả phần trong một buổi.

## Mốc đủ để áp dụng

Tự suy ra đạo hàm đơn giản, tính hai gradient tại cùng điểm và kiểm tra từng thành phần bằng sai phân.

Điểm kiểm tra code không thay thế phần giải thích. Với mỗi phép tính, nêu thêm đầu vào có ý nghĩa gì, kết quả được dùng ở đâu và một trường hợp cần từ chối hoặc đổi giả định.

## Thực hành và kiểm tra

Chạy `python 05-calculus/example.py`, tự viết `finite_difference`, `linear_gradients` trong `exercises.py`, kiểm tra bằng `python check_exercises.py --module 05`.

`python 05-calculus/case_study.py` đối chiếu công thức và sai phân trên dữ liệu suất ăn. Đại lượng đang đạo hàm là trung bình bình phương sai số; việc chọn loss và lặp tối ưu sẽ học đầy đủ ở phần 06.

## Bài tính tay và đọc sâu

Làm hai câu ở cuối từng bài hoặc dùng [sổ bài luyện](../WORKBOOK.md). Chỉ mở [lời giải](../WORKBOOK_ANSWERS.md) sau khi thử. Các ghi chú dài ở [notes](../notes/README.md) là phần đọc sau, không phải điều kiện trước ví dụ đầu.

[Phần tiếp](../06-optimization-and-ml/README.md)

[Mục lục chặng toán](../README.md)
