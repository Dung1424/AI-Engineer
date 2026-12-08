# Phần 02 — Đại số tuyến tính

Cần đọc được tọa độ, phép tổng và hàm số ở phần 01. Học lần lượt từng phép vector trước khi ghép ma trận.

## Thứ tự học

| Bài | Câu hỏi cần trả lời |
| --- | --- |
| 01 | [Vector: tọa độ và tổ hợp tuyến tính](lessons/01-vectors-and-combinations.md) |
| 02 | [Dot product: cộng các đóng góp có trọng số](lessons/02-dot-product.md) |
| 03 | [Độ dài và khoảng cách: đo hai câu hỏi khác nhau](lessons/03-length-and-distance.md) |
| 04 | [Cosine: so hướng sau khi bỏ độ dài](lessons/04-cosine-similarity.md) |
| 05 | [Ma trận: tính nhiều mẫu cùng một quy tắc](lessons/05-matrices-and-batches.md) |
| 06 | [Hệ phương trình: nhiều ràng buộc cho nhiều ẩn](lessons/06-systems-of-equations.md) |
| 07 | [Phép biến đổi tuyến tính và thứ tự xử lý](lessons/07-linear-transformations.md) |

Mỗi bài chỉ tập trung một cụm ý, có ví dụ tính đủ các bước và hai câu luyện. Đọc, tự tính, đối chiếu đáp án rồi mới chuyển bài. Không cần học xong cả phần trong một buổi.

## Mốc đủ để áp dụng

Tự tính dot/norm/cosine, dự đoán shape, giải một hệ hai ẩn và giải thích ý nghĩa phép nhân ma trận.

Điểm kiểm tra code không thay thế phần giải thích. Với mỗi phép tính, nêu thêm đầu vào có ý nghĩa gì, kết quả được dùng ở đâu và một trường hợp cần từ chối hoặc đổi giả định.

## Thực hành và kiểm tra

Chạy `python 02-linear-algebra/example.py` để đối chiếu vector, `python 02-linear-algebra/matrix_example.py` để đối chiếu ma trận. Tự viết các hàm trong `exercises.py` và `matrix_exercises.py`; kiểm tra bằng `python check_exercises.py --module 02`.

Luồng tìm kiếm: `python 02-linear-algebra/case_study.py`. Luồng dự báo hai đặc trưng: `python 02-linear-algebra/matrix_case_study.py`. Một bên xếp tài liệu theo cosine, một bên gom đặc trưng thành dự đoán. Không cần ép cả hai thành một chức năng.

## Bài tính tay và đọc sâu

Làm hai câu ở cuối từng bài hoặc dùng [sổ bài luyện](../WORKBOOK.md). Chỉ mở [lời giải](../WORKBOOK_ANSWERS.md) sau khi thử. Các ghi chú dài ở [notes](../notes/README.md) là phần đọc sau, không phải điều kiện trước ví dụ đầu.

[Phần tiếp](../03-statistics/README.md)

[Mục lục chặng toán](../README.md)
