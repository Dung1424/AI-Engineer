# Bài 02.06 — Hệ phương trình: nhiều ràng buộc cho nhiều ẩn

## Hai quan sát cùng ràng buộc một quy tắc

Giả sử một quan hệ đúng dạng y=wx+b. Hai cặp (x=1,y=3), (x=2,y=5) tạo hai phương trình w+b=3 và 2w+b=5. Cần tìm cùng một w,b thỏa cả hai.

Trừ phương trình đầu khỏi phương trình sau: w=2. Thế vào w+b=3 được b=1. Kiểm tra lại cả hai cặp. Thao tác này là khử một ẩn; nó áp các biến đổi giữ nguyên tập nghiệm của hệ.

## Vì sao hai phương trình chưa chắc đủ thông tin

Hệ w+b=3 và 2w+2b=6 có phương trình thứ hai chỉ là hai lần phương trình đầu. Chúng không cung cấp hai ràng buộc độc lập; mọi cặp w+b=3 đều thỏa.

Hệ w+b=3 và 2w+2b=7 lại mâu thuẫn vì vế trái thứ hai là hai lần vế trái đầu nhưng vế phải không gấp đôi. Không có nghiệm. Trong hình học, hai phương trình đầu cùng một đường, còn trường hợp mâu thuẫn là hai đường song song khác nhau.

Rank, hay hạng, đo số hướng/ràng buộc độc lập trong ma trận theo nghĩa đại số tuyến tính. Ở mức này, nhận ra hàng gấp đôi không thêm thông tin quan trọng hơn việc học thuộc thủ tục tính hạng ma trận lớn.

## Viết hệ thành ma trận

Với hệ đầu, A=[[1,1],[2,1]], theta=[w,b], targets=[3,5]. Viết A@theta=targets. Phép nhân hàng dot vector tạo đúng mỗi vế trái. `np.linalg.solve(A,targets)` cho [2,1]; hãy giải tay trước rồi dùng để kiểm tra.

Nếu có nhiều điểm nhiễu, thường không có một đường thẳng đi qua tất cả. Khi đó thay mục tiêu “thỏa mọi phương trình chính xác” bằng “giảm sai số theo một tiêu chí”. Đó là cầu nối sang tối ưu ở phần 06.

Bạn chưa cần triển khai khử Gauss cho ma trận lớn hoặc chứng minh đầy đủ định lý về hạng. Cần phân biệt đủ thông tin, thông tin trùng và mâu thuẫn trong hệ nhỏ.

## Tự làm

**02.06A.** Giải x+y=5, 2x+y=8; kiểm tra kết quả.

**02.06B.** Hệ x+y=2, 2x+2y=4 có nghiệm duy nhất không? Thay số 4 bằng 5 thì sao?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải được hệ hai ẩn bằng khử và nhận ra có hay không có nghiệm duy nhất mà không phụ thuộc thư viện.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/05-matrices-and-batches.md) · [Bài tiếp](../../02-linear-algebra/lessons/07-linear-transformations.md)
