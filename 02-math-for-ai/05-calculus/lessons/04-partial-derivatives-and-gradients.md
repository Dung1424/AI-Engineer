# Bài 05.04 — Đạo hàm riêng và gradient: đang thay đổi cái gì

## Nhiều tham số, từng câu hỏi riêng

Model prediction=wx+b có hai tham số. Khi học trên dữ liệu đã cho, x,y là cố định. Đạo hàm loss theo w hỏi điều gì xảy ra nếu chỉ đổi w, giữ b. Đạo hàm theo b giữ w. Dấu ∂ thường dùng để nhắc đây là đạo hàm riêng của hàm nhiều biến.

Đừng nhầm với đạo hàm prediction theo x. Đạo hàm đó bằng w và mô tả độ nhạy theo đầu vào, không phải độ nhạy loss theo trọng số.

## Một mẫu để tính đầy đủ

Cho x=2,y=5,w=1,b=0. Prediction=2, error=−3, loss=9. Dùng chain rule:

∂L/∂w=2error×x=−12; ∂L/∂b=2error=−6.

Cả hai âm nghĩa là tăng riêng w hoặc b một chút sẽ giảm loss tại điểm hiện tại. Điều đó không hứa một bước tăng rất lớn vẫn tốt.

Có thể suy ra trực tiếp: tăng w thêm δ làm error thành e+xδ. Hiệu loss=(e+xδ)²−e²=2exδ+x²δ². Chia δ và cho δ→0 được 2ex. Đạo hàm theo b tương tự với x thay bằng 1.

## Nhiều mẫu dùng loss trung bình

Với MSE là trung bình bình phương sai số, đạo hàm cũng lấy trung bình: grad_weight=2mean(error*x), grad_bias=2mean(error). Với x=[1,2], y=[3,5], w=1,b=0, errors=[−2,−3], gradient là [−8,−5].

Vector các đạo hàm riêng gọi là gradient ∇L. Khi thay đổi tham số một lượng nhỏ Δθ, thay đổi loss xấp xỉ dot(gradient,Δθ). Đó là nơi đại số tuyến tính gặp giải tích.

## Áp dụng và giới hạn

Dùng gradient làm dữ kiện cho thuật toán cập nhật ở phần 06. Giá trị gradient 0 chưa chứng minh cực tiểu: tại x=0, cả x² và −x² có đạo hàm 0, nhưng một bên cực tiểu, bên kia cực đại. Cần xét vùng lân cận và bài toán cụ thể.

## Tự làm

**05.04A.** Với x=1,y=4,w=2,b=0, tính prediction, error, loss và hai đạo hàm riêng.

**05.04B.** Vì sao hai gradient trong một bước gradient descent cần tính tại cùng bộ tham số cũ?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được hai gradient từ một/bộ mẫu nhỏ, nêu rõ các đại lượng đang giữ cố định.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/03-chain-rule.md) · [Bài tiếp](../../05-calculus/lessons/05-numerical-gradient-checks.md)
