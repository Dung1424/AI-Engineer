# Bài 05.01 — Đạo hàm bắt đầu từ tốc độ thay đổi

## Từ một đoạn đến một điểm

Cho f(x)=x². Từ x=3 lên 4, đầu ra tăng từ 9 lên 16. Tỷ lệ thay đổi trung bình là (16−9)/(4−3)=7. Trên đường cong, tỷ lệ của đoạn dài chưa phản ánh đúng độ dốc ngay tại x=3.

Thu nhỏ bước h từ x=3:

| h | f(3+h)−f(3) | Chia cho h |
| --- | --- | --- |
| 1 | 7 | 7 |
| 0.1 | 0.61 | 6.1 |
| 0.01 | 0.0601 | 6.01 |
| 0.001 | 0.006001 | 6.001 |

Các tỷ lệ tiến về 6. Đạo hàm là giới hạn của tỷ lệ thay đổi khi h tiến tới 0, nếu giới hạn tồn tại. Không thay h=0 vào phép chia; ta xét các h khác 0 ngày càng nhỏ.

## Suy ra công thức thay vì chỉ nhớ

$$
\frac{(x+h)^2-x^2}{h}
=\frac{2xh+h^2}{h}=2x+h.
$$

Khi h→0, kết quả tiến về 2x. Vậy f'(x)=2x, tại x=3 bằng 6. Tại x=−3 đạo hàm bằng −6, dù giá trị f vẫn là 9. Giá trị hàm và độ nhạy của hàm là hai đại lượng khác nhau.

## Dùng đạo hàm để xấp xỉ

Với thay đổi δ nhỏ, f(x+δ)≈f(x)+f'(x)δ. Tại x=3, δ=0.01, dự báo mức tăng 6×0.01=0.06; mức tăng thật là 0.0601. Phần khác biệt 0.0001 bằng δ² đã bỏ qua.

Tiếp tuyến là đường thẳng đi qua điểm đang xét với độ dốc đạo hàm. Nó mô tả xấp xỉ cục bộ; không phải đường trùng toàn bộ hàm ở xa điểm đó.

![Độ dốc đoạn và tại điểm](../../figures/derivative.png)

## Áp dụng và mức cần học

Đạo hàm cho biết một đầu ra nhạy thế nào với một thay đổi nhỏ của đầu vào. Trong huấn luyện, sau này đầu vào được thay đổi sẽ là tham số của loss. Trước hết cần đọc được dấu và độ lớn trong ví dụ một biến này.

Chưa cần chứng minh giới hạn bằng epsilon–delta. Cần tự khai triển x², đọc bảng h nhỏ dần và giải thích tại sao không chia trực tiếp cho 0.

## Tự làm

**05.01A.** Tại x=2, f(x)=x² có đạo hàm bao nhiêu? Dự báo mức tăng khi x tăng 0.01 và tính mức tăng thật.

**05.01B.** f(3)=9 và f'(3)=6 có mâu thuẫn không? Nêu ý nghĩa mỗi số.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được đạo hàm như độ nhạy cục bộ và tự suy ra đạo hàm x² bằng khai triển.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/06-expectation-and-variance.md) · [Bài tiếp](../../05-calculus/lessons/02-basic-derivative-rules.md)
