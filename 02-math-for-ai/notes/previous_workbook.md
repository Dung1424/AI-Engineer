> Phiên bản trước để tra cứu. Học theo [mục lục mới](../README.md), không theo số bài cũ.

# Bài tập hiểu bản chất — Làm trước khi mở đáp án

Mỗi bài có ba câu. Với câu tính toán, ghi từng bước và đơn vị nếu có. Với câu giải thích, viết câu có lý do; chỉ chép công thức chưa trả lời được câu hỏi.

Có thể dùng Python kiểm tra **sau khi đã tính tay**. Đáp án lập luận được tách tại [WORKBOOK_ANSWERS.md](previous_workbook_answers.md); đáp án code nằm trong `solutions.py` từng bài.

## Bài 01 — Dự đoán và loss

**01A.** Giá trị thật y=[2,4,6], model A dự đoán [1,4,8]. Lập bảng sai số có dấu, trị tuyệt đối và bình phương. Tính trung bình sai số có dấu, MAE và MSE. Trung bình sai số có dấu cho bạn biết gì và che mất điều gì?

**01B.** Model B dự đoán [2,4,9] trên cùng y. So MAE, MSE với A. Hai model có cùng MAE mà khác MSE được không? Phép bình phương đang ưu tiên cách phân bố lỗi nào?

**01C.** Lặp nguyên ba mẫu của A thêm một lần, tổng bình phương và MSE đổi thế nào? Nếu model khớp đúng cả ba mẫu, bạn có thể chắc nó đúng ở đầu vào mới không? Nêu một lý do cụ thể.

## Bài 02 — Vector

**02A.** Cho a=[1,−2,2], b=[2,1,2]. Tính dot, hai norm và cosine. Vì sao hai số âm xuất hiện trong phép tính nhưng norm không âm?

**02B.** Với a=[1,2], c=[2,4], tính cosine và khoảng cách Euclidean. Hai kết quả có mâu thuẫn không? Cosine=1 có phải “xác suất hai đối tượng là một bằng 100%” không? Nếu c=[0,0] thì sao?

**02C.** Hai đặc trưng là số năm kinh nghiệm và thu nhập tính bằng nghìn đồng, với a=[1,1000], b=[2,1000]. Khi đổi thu nhập sang triệu đồng, a thành [1,1], b thành [2,1]. Cosine có giữ nguyên không? Tính cosine sau đổi đơn vị và giải thích vì sao phải cân nhắc thang đo. Không cần bấm chính xác cosine trước đổi đơn vị.

## Bài 03 — Ma trận

**03A.** X=[[1,0],[2,3]], weights=[4,−1], bias=2. Tính riêng `X * weights`, `X @ weights`, rồi dự đoán cuối. Mỗi kết quả giữ hoặc gộp thông tin gì?

**03B.** X có 5 mẫu, mỗi mẫu 3 đặc trưng. Muốn 2 đầu ra tuyến tính cho mỗi mẫu, ma trận W có shape nào? Đầu ra có shape nào? Giải thích từ “một ô được tạo ra thế nào”, không chỉ nêu quy tắc kích thước.

**03C.** A=[[1,2],[0,1]], B=[[2,0],[1,3]]. Tính AB và BA. Một bạn nói “cùng là nhân nên đổi thứ tự được”; bạn dùng kết quả nào để phản biện? Nếu phép biến đổi có ý nghĩa xử lý dữ liệu, đổi thứ tự tương ứng đổi điều gì?

## Bài 04 — Thống kê

**04A.** Với [1,3,5], tính mean, median, tổng độ lệch, phương sai chia n, phương sai chia n−1 và độ lệch chuẩn chia n. Nếu nhân mọi giá trị với 10, mean, phương sai và std tăng bao nhiêu lần?

**04B.** Tổng thể cho 0 hoặc 2 với xác suất bằng nhau. Lấy hai lần độc lập. Tự liệt kê bốn mẫu có thể có và tính hai cách phương sai cho từng mẫu. Lấy trung bình qua bốn mẫu. Vì sao chia n−1 sửa được độ lệch trung bình nhưng không bảo đảm từng mẫu chính xác hơn?

**04C.** Với ba cặp x=[−1,0,1], y=[1,0,1], hãy trừ mean hai dãy rồi tính tử số Pearson. Tại sao r=0 nhưng không thể kết luận y không liên quan đến x? Đề xuất một cách nhìn dữ liệu giúp thấy quan hệ mà Pearson bỏ qua.

## Bài 05 — Xác suất

**05A.** Có 2,000 email, 5% spam. Bộ phát hiện đánh dấu 80% spam, đồng thời đánh dấu nhầm 10% thư thường. Lập bảng số đếm. Tính P(bị đánh dấu | spam), P(spam | bị đánh dấu) và P(bị đánh dấu). Giải thích ba mẫu số khác nhau.

**05B.** Tung xúc xắc cân bằng. A là “số chẵn”, B là “số lớn hơn 3”. Tính P(A), P(B), P(A∩B), P(A|B). A,B độc lập hay không? Chúng có loại trừ nhau không?

**05C.** Ba phép thử độc lập có cùng xác suất thành công 0.2. Tính xác suất đúng hai thành công và ít nhất một thành công. Vì sao “ít nhất một” có thể tính bằng biến cố bù? Nếu xác suất các lần đổi theo lịch sử kết quả, công thức Binomial trên còn áp dụng trực tiếp không?

## Bài 06 — Đạo hàm

**06A.** Với f(x)=3x²+2, dùng khai triển f(x+h)−f(x) để suy ra đạo hàm, rồi tính tại x=2. Khi x tăng 0.01, dự báo mức tăng f bằng đạo hàm. So với mức tăng thật và chỉ ra phần bị bỏ qua.

**06B.** x=[1,3], y=[2,6], w=1,b=1. Tính prediction, error, MSE, grad_weight, grad_bias. Nếu chỉ tăng w thêm 0.001 và giữ b, đạo hàm dự báo loss thay đổi bao nhiêu? Tính lại loss thật để đối chiếu.

**06C.** Một bạn thấy gradient bằng 0 tại x=0 và kết luận đã tìm được điểm nhỏ nhất. Dùng f(x)=x² và g(x)=−x² để kiểm tra lập luận đó. Bạn cần thêm thông tin gì về vùng lân cận?

## Bài 07 — Gradient descent

**07A.** Với x=[1,2], y=[3,5], khởi tạo w=1,b=0, η=0.1. Tự tính gradient, tham số sau một bước, dự đoán và MSE mới. Hai gradient có được tính bằng hai bộ tham số khác nhau không?

**07B.** Với L(w)=(w−3)², w ban đầu 0, η=1.1, tính hai bước và loss tương ứng. Dùng quy luật w_new−3=(1−2η)(w−3) giải thích tại sao phân kỳ. Với η=0.6 có vượt qua 3 không, và có hội tụ không?

**07C.** Chỉ có mẫu x=2,y=5. Nêu ba cặp w,b có loss bằng 0 và dự đoán tại x=3 của chúng. Điều đó nói gì về lượng thông tin trong dữ liệu? Bạn muốn bổ sung quan sát nào? Có nên dùng kết quả test để liên tục chọn learning rate rồi vẫn báo đó là đánh giá độc lập không?

## Tự đánh giá sau khi làm

Chọn một câu từng làm sai và giải thích vì sao cách cũ sai. Đổi các con số, làm lại mà không nhìn lời giải. Chỉ ghi hoàn thành bài khi vừa tính được vừa trả lời được câu hỏi “vì sao”; bộ kiểm tra code không đo thay phần đó.
