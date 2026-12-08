# Bài 01.06 — Chỉ số và tổng: mở công thức thành từng dòng

## Một tên cho nhiều giá trị

Có x₁=2, x₂=4, x₃=6. Chỉ số i chỉ phần tử thứ i, không phải nhân x với i. n=3 là số phần tử. Trong code `values = [2,4,6]`, phần tử đầu là `values[0]`; toán ở bài này đánh số từ 1, Python từ 0.

Ký hiệu sigma Σ là cộng các biểu thức được chỉ định:

$$
\sum_{i=1}^{3}x_i=x_1+x_2+x_3=2+4+6=12.
$$

Cận dưới i=1 cho biết bắt đầu ở đâu, cận trên 3 cho biết kết thúc ở đâu. Viết n thay 3 giúp cùng công thức dùng cho số phần tử khác.

## Đọc từ biểu thức bên trong ra ngoài

Với tổng x_i², bình phương từng phần tử rồi mới cộng: 2²+4²+6²=56. Với bình phương của tổng, cộng trước rồi bình phương: (2+4+6)²=144. Hai biểu thức làm các thao tác theo thứ tự khác nhau nên không thể đổi chỗ.

Chia tổng 12 cho n=3 được 4, tức trung bình các giá trị. Chia tổng bình phương 56 cho 3 được 56/3≈18.666667, không bằng bình phương trung bình 4²=16. Viết ra ba số cụ thể trước sẽ giúp nhìn đúng thứ tự khi gặp công thức dài hơn.

## Ghép hai dãy theo chỉ số

Nếu a=[1,2,3], b=[4,5,6], tổng a_i*b_i là 1×4+2×5+3×6=32. Chỉ số chung i ghép phần tử cùng vị trí. Hai dãy cần thống nhất ý nghĩa và số phần tử; không tự bỏ phần dư rồi vẫn coi kết quả đúng.

Phép này sẽ thành dot product ở phần 02. Ở đây mục tiêu chỉ là đọc cách ghép cặp và cộng, chưa cần hình học vector.

## Áp dụng vào đọc tài liệu AI

Khi gặp công thức có Σ, thay n bằng 2 hoặc 3, mở ra từng số hạng, xác định thao tác trong ngoặc, rồi mới nghĩ tới code. `sum(value ** 2 for value in values)` tương ứng tổng bình phương. Để lấy trung bình, chia cả tổng cho `len(values)`. Tập rỗng không có trung bình theo phép chia đó.

Bạn sẽ dùng cùng kỹ năng khi đọc phương sai, xác suất có trọng số, dot product và loss. Hiểu cách mở tổng giúp mỗi công thức mới chỉ còn cần học ý nghĩa đại lượng bên trong.

## Tự làm

**01.06A.** Với x=[1,3], tính tổng x_i² và (tổng x_i)².

**01.06B.** Với a=[2,−1], b=[3,4], mở và tính tổng a_i*b_i; viết ý nghĩa của chỉ số chung.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự mở được tổng có chỉ số, phân biệt thứ tự cộng/bình phương và chuyển một tổng đơn giản thành code.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/05-powers-roots-and-logarithms.md) · [Bài tiếp](../../02-linear-algebra/lessons/01-vectors-and-combinations.md)
