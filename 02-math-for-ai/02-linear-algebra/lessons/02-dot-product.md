# Bài 02.02 — Dot product: cộng các đóng góp có trọng số

## Từ hai đặc trưng tới một điểm

Một ngày có vector x=[3,1]. Quy tắc dự báo coi mỗi bàn đóng góp 2 suất, mỗi đơn giao 1 suất. Bộ hệ số w=[2,1]. Tính riêng 3×2=6 và 1×1=1, rồi cộng 7. Thêm mức nền b=1 thì dự báo 8 suất.

Phần “nhân từng cặp rồi cộng” gọi là dot product: x·w=7. Hai vector đi vào, một số đi ra. Mỗi đặc trưng được ghép đúng với hệ số của nó; vì vậy số chiều và thứ tự phải khớp.

$$
x\cdot w=\sum_{j=1}^{d}x_jw_j.
$$

Với d=2, công thức chỉ là x₁w₁+x₂w₂. Không có thao tác nào mới ngoài tổng theo chỉ số của phần 01.

## Dấu và độ lớn có ý nghĩa

Cho a=[1,−2,3], b=[4,0,−1]. Ba đóng góp là 4,0,−3; dot bằng 1. Kết quả nhỏ có thể do các đóng góp trái dấu bù nhau, không phải do mọi tọa độ đều nhỏ.

Giữ b=[1,2] và a=[3,4], dot=11. Đổi a thành 2a=[6,8], dot=22. Dot bị ảnh hưởng bởi độ lớn vector. Vì vậy nếu dùng nó để xếp hạng, một đối tượng dài hơn có thể được điểm lớn hơn dù hướng không đổi.

## Áp dụng vào model và tìm kiếm

Trong model tuyến tính, dot gom đóng góp đặc trưng thành một dự đoán trước bias. Trong một số hệ thống tìm kiếm, dot là điểm tương hợp giữa hai biểu diễn. Cần hiểu model tạo biểu diễn có coi độ lớn là thông tin hữu ích không; bài cosine sẽ cho cách so hướng sau khi loại ảnh hưởng độ dài.

Ở mức này, tự ghi bảng ba cột: giá trị đặc trưng, hệ số, tích. Cộng cột tích rồi đối chiếu `np.dot` hoặc toán tử `@`. Đừng chỉ nhìn một số cuối, vì sai thứ tự cột có thể cho một số vẫn hợp lệ về kiểu dữ liệu.

## Tự làm

**02.02A.** Tính dot của [2,3] và [−1,4], ghi từng đóng góp.

**02.02B.** Với weights=[2,1], bias=1, dự báo cho [0,3]. Đổi thứ tự đặc trưng có còn cùng ý nghĩa không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được dot nhiều chiều và giải thích từng tích đóng góp gì vào kết quả số.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/01-vectors-and-combinations.md) · [Bài tiếp](../../02-linear-algebra/lessons/03-length-and-distance.md)
