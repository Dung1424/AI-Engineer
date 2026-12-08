# Bài 01.05 — Lũy thừa, căn và log: phép tính thuận và phép tính ngược

## Lũy thừa đếm số lần xuất hiện của một thừa số

2³=2×2×2=8. Nếu số bản sao tăng gấp đôi qua mỗi vòng, từ 1 bản sau ba vòng được 2³=8 bản. Đây là tăng theo phép nhân, khác tăng thêm 2 mỗi vòng.

Với a khác 0, a⁰=1 và a⁻¹=1/a. Chẳng hạn 10⁻³=1/1000=0.001, cách viết thường gặp ở learning rate. 1e−3 trong Python là 0.001, không phải số Euler e trừ 3.

Bình phương số âm cần ngoặc: (−3)²=9, còn −3²=−9 theo thứ tự phép toán. Python tương ứng `(-3) ** 2` và `-3 ** 2`.

## Căn hỏi ngược về bình phương

Căn bậc hai không âm của 25 là 5 vì 5²=25. Phương trình x²=25 có hai nghiệm ±5, nhưng ký hiệu √25 chọn giá trị không âm 5. Với số thực, √x yêu cầu x≥0.

Nếu x đo bằng mét, x² đo bằng mét vuông. Lấy căn phương sai sau này giúp trở lại đơn vị gốc. Norm của vector cũng dựa trên căn tổng bình phương; bạn sẽ học vì sao ở phần 02.

## Log hỏi cần số mũ bao nhiêu

log₂(8)=3 vì 2³=8. log₁₀(100)=2 vì 10²=100. Cơ số cho biết đang lấy lũy thừa của số nào; khi nói log phải xem quy ước cơ số.

ln là log cơ số e, với e≈2.71828; exp(t)=eᵗ. Chúng làm ngược nhau: ln(exp(t))=t và exp(ln(x))=x với x>0. Tại đây chỉ cần hiểu quan hệ thuận/ngược và đọc đồ thị, chưa cần chứng minh nguồn gốc của e.

Log thực yêu cầu đối số dương. log(0) không phải 0. log(1)=0 vì cơ số mũ 0 cho 1. Với cùng cơ số hợp lệ, log(ab)=log(a)+log(b): chẳng hạn log₂(2×4)=3, còn log₂2+log₂4=1+2=3.

## Áp dụng vừa đủ

Dùng lũy thừa để đọc cấp độ tăng trưởng, căn để đọc độ lớn về đơn vị gốc, log để chuyển quan hệ nhân sang cộng. Những ứng dụng với xác suất và cross-entropy nằm ở phần 04 và 06; chưa cần làm bài loss ở đây. Trong Python, dùng `math.sqrt`, `math.log`, `math.log2`, `math.exp`, rồi kiểm tra miền đầu vào.

## Tự làm

**01.05A.** Tính 3², √81, 10⁻², log₂16 và ln(exp(2)).

**01.05B.** Phân biệt √36 với các nghiệm của x²=36. Có tính log của −1 trong phạm vi số thực không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được lũy thừa âm, phân biệt căn với giải phương trình bình phương và biết log đang hỏi ngược điều gì.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/04-functions-and-graphs.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/06-sums-and-indices.md)
