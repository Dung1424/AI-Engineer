> Phiên bản trước để tra cứu. Học theo [mục lục mới](../README.md), không theo số bài cũ.

# Đáp án lập luận — Đọc sau khi đã tự làm

Đây là một cách trình bày. Bạn có thể dùng cách khác nếu chỉ rõ đại lượng, phép tính và giả định. Đề gốc ở [WORKBOOK.md](previous_workbook.md).

## Bài 01

**01A.** Sai số A=[−1,0,2]; trị tuyệt đối [1,0,2]; bình phương [1,0,4]. Trung bình có dấu=1/3, MAE=1, MSE=5/3. Số 1/3 cho thấy mức lệch có dấu trung bình theo quy ước dự đoán trừ thật; nó không đo đầy đủ độ lớn lỗi vì lỗi âm và dương đã bù bớt nhau.

**01B.** B có sai số [0,0,3], MAE=3/3=1, MSE=9/3=3. Hai model cùng tổng độ lệch tuyệt đối nhưng B dồn lỗi vào một mẫu lớn hơn. Bình phương khiến cách dồn lỗi đó bị phạt nặng hơn: MSE ưu tiên A trên bộ này, còn MAE đánh giá ngang nhau.

**01C.** Lặp dữ liệu: tổng bình phương từ 5 lên 10, n từ 3 lên 6, MSE vẫn 10/6=5/3. Khớp ba điểm chưa chắc đúng tại điểm khác; có thể chọn nhiều hàm khác nhau cùng đi qua ba điểm nhưng khác ở phần còn lại, hoặc dữ liệu mới thuộc điều kiện khác.

## Bài 02

**02A.** Dot=1×2+(−2)×1+2×2=4. Hai norm đều √9=3, cosine=4/9≈0.444444. Norm lấy căn không âm của tổng bình phương; dấu tọa độ góp vào hướng, không làm độ dài âm.

**02B.** Dot=10, norm_a=√5, norm_c=√20=2√5, cosine=1. Khoảng cách=norm(c−a)=norm([1,2])=√5. Không mâu thuẫn: cùng hướng vẫn khác độ dài. Cosine là phép đo hình học, không phải xác suất đồng nhất. Với c=0, mẫu số cosine bằng 0 nên không xác định.

**02C.** Trước đổi đơn vị, tọa độ 1000 chi phối cả hai vector nên hai hướng rất gần nhau. Sau đổi, dot=3, hai norm √2 và √5, cosine=3/√10≈0.948683. Đổi thang một tọa độ khác với nhân **toàn bộ vector** với một số dương, nên không có bảo đảm giữ cosine. Chọn đơn vị hoặc chuẩn hóa cần dựa vào ý nghĩa đặc trưng; không có một cách đổi đơn vị tự động tối ưu cho mọi mục tiêu.

## Bài 03

**03A.** Nhân từng phần tử: [[4,0],[8,−3]]. Nhân ma trận-vector: [4,5]. Cộng bias: [6,7]. Kết quả đầu giữ hai đóng góp riêng cho mỗi mẫu; kết quả thứ hai đã cộng chúng thành một điểm; kết quả cuối dịch điểm bằng bias.

**03B.** X shape (5,3), W shape (3,2), kết quả (5,2). Mỗi cột W chứa ba trọng số cho một đầu ra. Ô (i,j) lấy ba đặc trưng hàng i nhân ba hệ số cột j rồi cộng. Có năm hàng mẫu và hai bộ trọng số nên có mười ô đầu ra.

**03C.** AB=[[4,6],[1,3]], BA=[[2,4],[1,5]]. Chúng khác nhau dù cả hai tích đều hợp lệ. Đổi thứ tự nhân là đổi thứ tự các phép biến đổi; kết quả trung gian và cuối thường đổi. Có trường hợp đổi thứ tự còn làm kích thước không hợp lệ.

## Bài 04

**04A.** Mean=3, median=3, độ lệch [−2,0,2], tổng độ lệch 0, tổng bình phương 8. Phương sai chia n=8/3, chia n−1=4, std chia n=√(8/3)≈1.632993. Nhân dữ liệu với 10 làm mean gấp 10, độ lệch gấp 10, phương sai gấp 100, std gấp 10. Đó là lý do phải kiểm tra đơn vị.

**04B.** Bốn mẫu [0,0], [0,2], [2,0], [2,2] đồng xác suất. Phương sai chia n lần lượt [0,1,1,0], trung bình 0.5. Chia n−1 cho [0,2,2,0], trung bình 1, bằng phương sai tổng thể. Với riêng [0,2], chia n chính xác hơn; hiệu chỉnh nhắm tới trung bình qua các lần lấy mẫu độc lập, không hứa từng mẫu tốt hơn. Với [0,0], cả hai cách vẫn không nhìn thấy giá trị 2 chưa được quan sát.

**04C.** Mean_x=0, mean_y=2/3. Vector độ lệch là [−1,0,1] và [1/3,−2/3,1/3]. Dot=−1/3+0+1/3=0, hai norm khác 0 nên r=0. Nhưng y=x² với cả ba cặp; quan hệ phi tuyến bị một đại lượng chỉ đo liên hệ tuyến tính bỏ qua. Vẽ các cặp điểm hoặc xét y theo x² sẽ thấy cấu trúc.

## Bài 05

**05A.** Có 100 spam và 1,900 thư thường. Spam bị đánh dấu 80, không đánh dấu 20. Thư thường bị đánh dấu nhầm 190, không đánh dấu 1,710. Tổng bị đánh dấu 270.

P(bị đánh dấu|spam)=80/100=0.8; mẫu số chỉ gồm spam. P(spam|bị đánh dấu)=80/270=8/27≈0.296296; mẫu số chỉ gồm thư bị đánh dấu. P(bị đánh dấu)=270/2000=0.135; mẫu số là toàn bộ email. Số báo nhầm nhiều vì nhóm thư thường lớn.

**05B.** A={2,4,6}, B={4,5,6}, giao={4,6}. P(A)=P(B)=1/2, P(giao)=1/3, P(A|B)=2/3. Không độc lập vì 2/3 khác 1/2; cũng có thể kiểm tra 1/3 khác (1/2)×(1/2). Không loại trừ nhau vì giao không rỗng.

**05C.** Đúng hai thành công có ba vị trí lựa chọn, mỗi thứ tự xác suất 0.2²×0.8=0.032; tổng 0.096. Ít nhất một là bù của không thành công lần nào, nên xác suất 1−0.8³=0.488. Hai biến cố phủ hết mọi khả năng và không giao nhau. Nếu các lần không độc lập hoặc p thay đổi, công thức Binomial với cùng p không áp dụng trực tiếp; cần mô hình phù hợp cách phụ thuộc đó.

## Bài 06

**06A.** f(x+h)−f(x)=6xh+3h², chia h được 6x+3h. Giới hạn h→0 cho f'(x)=6x, tại 2 bằng 12. Tăng x thêm 0.01 dự báo f tăng khoảng 0.12. Mức tăng thật=3×(2.01²−2²)=0.1203. Phần bỏ qua=3×0.01²=0.0003, bậc hai theo bước thay đổi.

**06B.** Prediction=[2,4], error=[0,−2], MSE=2. Grad_weight=(2/2)×(0×1+(−2)×3)=−6; grad_bias=(2/2)×(0−2)=−2. Chỉ tăng w thêm 0.001 thì dự báo ΔL≈−6×0.001=−0.006. Tham số mới w=1.001,b=1 cho error=[0.001,−1.997], MSE=1.994005; thay đổi thật −0.005995, gần dự báo. Không nhân thêm grad_bias vì b không đổi.

**06C.** Cả hai đạo hàm tại 0 bằng 0. x² không âm, tại 0 bằng 0 nên đó là cực tiểu. −x² không dương, tại 0 bằng 0 nên đó là cực đại. Cần xét giá trị xung quanh hoặc thông tin độ cong phù hợp, không chỉ một giá trị gradient. Với hàm nhiều biến còn cần xét nhiều hướng.

## Bài 07

**07A.** Prediction=[1,2], error=[−2,−3], MSE=6.5. Hai gradient theo w,b là −8,−5. w_new=1−0.1×(−8)=1.8; b_new=0−0.1×(−5)=0.5. Prediction mới [2.3,4.1], error [−0.7,−0.9], MSE=(0.49+0.81)/2=0.65. Hai gradient cùng tính tại w=1,b=0; không dùng w đã cập nhật để tính gradient b trong bước này.

**07B.** Gradient đầu −6, w₁=6.6, loss₁=3.6²=12.96. Gradient tiếp 7.2, w₂=6.6−1.1×7.2=−1.32, loss₂=(−4.32)²=18.6624. Sai lệch mỗi bước nhân −1.2, vừa đổi dấu vừa tăng độ lớn. Với η=0.6, hệ số −0.2 đổi dấu nhưng thu độ lớn còn 1/5 nên vượt qua cực tiểu và vẫn hội tụ. Kết luận này dành cho đúng loss bậc hai đã cho.

**07C.** (w,b)=(2,1), (1,3), (0,5) đều dự đoán 5 tại x=2. Tại x=3 chúng lần lượt cho 7,6,5. Một mẫu không xác định duy nhất hai tham số. Bổ sung quan sát tại x khác, chẳng hạn x=3, giúp phân biệt các đường; dữ liệu nhiễu cần nhiều quan sát và đánh giá hơn. Dùng test liên tục để chọn cấu hình khiến cấu hình phụ thuộc test, không còn là đánh giá độc lập như ban đầu. Dùng validation để lựa chọn rồi giữ test cho lần đánh giá cuối theo thiết kế phù hợp.

## Kiểm tra lại mức hiểu

Chọn một câu giải thích mà bạn có thể tự tạo phản ví dụ. Ví dụ “cosine=1 nghĩa là cùng đối tượng” bị phản biện bằng hai vector cùng hướng nhưng khác độ dài. Tự tạo phản ví dụ là dấu hiệu hiểu điều kiện của phát biểu rõ hơn việc chỉ nhớ một công thức.
