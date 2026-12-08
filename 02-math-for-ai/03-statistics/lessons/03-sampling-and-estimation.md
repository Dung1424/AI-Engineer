# Bài 03.03 — Tổng thể, mẫu và vì sao có chia n−1

## Hai câu hỏi khác nhau

Tổng thể là nhóm ta muốn hiểu, ví dụ mọi request trong một giai đoạn. Mẫu là một phần được quan sát hoặc chọn ra. Nếu mô tả chính ba giá trị đang có, phương sai chia n là phép tính trực tiếp. Nếu dùng một mẫu để ước lượng phương sai tổng thể chưa biết, ta đang làm suy luận từ phần sang toàn bộ.

Mẫu chọn lệch có thể không đại diện. Chỉ ghi request thành công sẽ bỏ sót request lỗi; tăng số lượng trong nhóm đã bị chọn lệch không tự sửa được điều đó.

## Mean mẫu khớp dữ liệu của chính nó

Mean mẫu làm tổng bình phương độ lệch nhỏ nhất trong các dự đoán bằng một hằng số. Vì nó được chọn từ chính mẫu, các giá trị có xu hướng trông ít phân tán hơn quanh mean này so với quanh mean tổng thể chưa biết.

Một hiệu chỉnh thường dùng là lấy tổng bình phương lệch quanh mean mẫu chia n−1. Kết quả là ước lượng không lệch của phương sai tổng thể khi các quan sát độc lập, cùng phân phối và có phương sai hữu hạn. “Không lệch” nói về trung bình kết quả qua nhiều lần lấy mẫu, không nói từng mẫu đều chính xác.

## Kiểm chứng bằng bốn khả năng

Tổng thể nhận 0 hoặc 2, hai giá trị đồng khả năng. Mean thật 1, phương sai thật 1. Lấy hai lần không ảnh hưởng nhau, có bốn cặp đồng xác suất:

| Mẫu | Mean | Tổng bình phương lệch | Chia 2 | Chia 1 |
| --- | --- | --- | --- | --- |
| [0,0] | 0 | 0 | 0 | 0 |
| [0,2] | 1 | 2 | 1 | 2 |
| [2,0] | 1 | 2 | 1 | 2 |
| [2,2] | 2 | 0 | 0 | 0 |

Trung bình cột chia n là 0.5; cột chia n−1 là 1. Nhưng với mẫu [0,2], chia n đã đúng 1 còn chia n−1 cho 2. Hiệu chỉnh không bảo đảm từng mẫu tốt hơn.

## Áp dụng vừa đủ

Trong NumPy, `ddof=0` dùng n, `ddof=1` dùng n−1. Ghi quy ước khi so kết quả. Với một phần tử, không tính phương sai chia n−1 vì mẫu số 0. Những khái niệm như khoảng tin cậy và kiểm định cần học thêm khi đánh giá bất định hoặc làm A/B testing; chưa phải điều kiện để tính xong ví dụ này.

## Tự làm

**03.03A.** Tính phương sai chia n và n−1 cho [2,4].

**03.03B.** Một mẫu [0,0] lấy từ tổng thể {0,2} cho phương sai 0 theo cả hai cách. Có thể kết luận tổng thể không biến thiên không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nói được mình đang mô tả mẫu hay ước lượng tổng thể và giải thích đúng phạm vi hiệu chỉnh n−1.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/02-variance-and-standard-deviation.md) · [Bài tiếp](../../03-statistics/lessons/04-correlation.md)
