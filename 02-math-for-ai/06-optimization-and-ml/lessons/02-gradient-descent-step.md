# Bài 06.02 — Một bước học: vì sao trừ gradient

## Đổi tham số theo độ nhạy

Với L(w)=(w−3)², đạo hàm 2(w−3). Tại w=0, gradient=−6. Muốn giảm loss cần tăng w ở vùng gần đó. Công thức w_new=w−η×gradient làm đúng hướng: với η=0.15, w_new=0.9 và loss từ 9 xuống 4.41.

η là learning rate, hệ số nhân gradient. Bước thực tế còn phụ thuộc độ lớn gradient; η không phải mức giảm loss cố định. Với nhiều tham số, dùng vector gradient tại cùng điểm cũ rồi cập nhật các thành phần.

## Vì sao hướng trừ có cơ sở

Từ phần giải tích, ΔL≈gradient·Δθ. Chọn Δθ=−η gradient thì xấp xỉ bằng −η norm(gradient)². Với gradient khác 0 và bước đủ nhỏ, dự báo loss giảm. Vì đây là quan hệ cục bộ, bước lớn vẫn có thể làm kết quả xấu đi.

Với riêng loss trên, w_new−3=(1−2η)(w−3). Muốn sai lệch thu nhỏ cần |1−2η|<1, tức 0<η<1. η=1 làm w qua lại 0 và 6; η=1.1 làm độ lớn sai lệch tăng. Ngưỡng 1 chỉ dành cho đúng loss này, không phải quy tắc chọn learning rate mọi model.

![Các bước với một tham số](../../figures/gradient_descent.png)

## Hai tham số trong dự báo suất ăn

Ở w=2,b=1, train x=[1,2,3], y=[3,5,8], error=[0,0,−1]. Grad_weight=−2, grad_bias=−2/3. η=0.1 cho w_new=2.2,b_new=1.066667.

Dự đoán mới [3.266667,5.466667,7.666667], MSE≈0.133333, giảm từ 1/3. Hai mẫu đầu xấu hơn một chút nhưng lỗi trung bình tốt hơn; thuật toán đang tối ưu mục tiêu chung.

## Áp dụng

Tính dự đoán, sai số và hai gradient bằng tham số cũ, cập nhật cả hai, rồi đo lại loss. Không sửa lịch sử để nó trông như giảm. Đổi η thành 1 trong ví dụ suất ăn sẽ làm MSE lên khoảng 20.333333: một cách kiểm chứng bước quá lớn phá hiệu quả dù hướng gradient ban đầu không đổi.

## Tự làm

**06.02A.** Với L(w)=(w−3)², w=0, η=0.1, tính w mới và loss mới.

**06.02B.** Nếu gradient theo w bằng −8 và η=0.05, w thay đổi bao nhiêu? Nếu gradient bằng 0 thì đã chắc cực tiểu chưa?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự thực hiện một bước cập nhật và kiểm chứng tác động thật, không mặc định mọi learning rate đều giảm loss.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/01-loss-functions.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/03-training-loop.md)
