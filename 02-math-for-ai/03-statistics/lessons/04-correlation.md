# Bài 03.04 — Tương quan: đo xu hướng tuyến tính, không chứng minh nguyên nhân

## Cần giữ đúng các cặp quan sát

x=[1,2,3], y=[2,4,6] là ba cặp (1,2),(2,4),(3,6). x tăng thì y tăng theo một đường thẳng. Nếu trộn thứ tự riêng y, bạn sẽ tạo ra các cặp dữ liệu khác.

Pearson correlation lấy hai vector sau khi trừ mean, rồi tính cosine. Với x, mean=2 nên dx=[−1,0,1]. Với y, mean=4 nên dy=[−2,0,2]. Dot=4, hai norm √2 và √8, r=4/(√2×√8)=1.

$$
r=\frac{\sum_i(x_i-\bar x)(y_i-\bar y)}
{\sqrt{\sum_i(x_i-\bar x)^2}\sqrt{\sum_i(y_i-\bar y)^2}}.
$$

Trừ mean bỏ mức nền, mẫu số bỏ độ lớn. Cộng một hằng số vào mọi y không đổi các độ lệch nên không đổi r. Nếu một dãy hằng thì norm sau trừ mean bằng 0, r không xác định.

## Dấu của r nói gì

r gần 1 gắn với quan hệ tuyến tính tăng; gần −1 gắn với tuyến tính giảm. Với y=[6,4,2], dy=[2,0,−2] ngược hướng dx nên r=−1. Độ lớn r không tự xác định bên nào gây ra bên nào.

Ví dụ người mua kem và số người đi bơi cùng tăng khi trời nóng. Chỉ nhìn tương quan giữa hai lượng không chứng minh mua kem làm người ta đi bơi; có thể có biến khác tác động cả hai.

## r=0 vẫn có thể có quan hệ

x=[−1,0,1], y=[1,0,1] thỏa y=x². Mean_x=0, mean_y=2/3. Tử số Pearson bằng (−1)(1/3)+0(−2/3)+1(1/3)=0, dù y hoàn toàn được xác định bởi x.

Vì vậy hãy vẽ các cặp điểm để tìm hình dạng, rồi mới dùng một con số tóm tắt. Tương quan hỗ trợ khảo sát đặc trưng, không thay thế kiểm tra dữ liệu, giả định và mục tiêu dự đoán.

## Tự làm

**03.04A.** Tính dấu và giá trị r của x=[1,2,3], y=[10,20,30].

**03.04B.** Vì sao không tính Pearson cho x=[2,2,2]? Một thư viện trả nan nên được hiểu thế nào?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính Pearson từ các độ lệch và nêu được phản ví dụ cho cả suy luận nhân quả lẫn suy luận độc lập từ r=0.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/03-sampling-and-estimation.md) · [Bài tiếp](../../03-statistics/lessons/05-standardization.md)
