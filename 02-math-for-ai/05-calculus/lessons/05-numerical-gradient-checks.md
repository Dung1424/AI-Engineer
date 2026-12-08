# Bài 05.05 — Kiểm tra gradient bằng một phép tính khác

## Công thức đúng phải phù hợp với thay đổi thực tế

Giả sử bạn vừa suy ra đạo hàm x² tại x=3 bằng 6. Có thể kiểm tra bằng sai phân trung tâm:

$$
\frac{f(x+h)-f(x-h)}{2h}.
$$

Với h=0.01, ((3.01)²−(2.99)²)/0.02=6. Đây là giá trị ước lượng từ các lần chạy hàm, không phải một quy tắc tự động đúng chính xác cho mọi hàm. Riêng x², dạng đối xứng khiến các số hạng gây sai lệch triệt tiêu trong số học chính xác.

## Kiểm tra từng tham số riêng

Với L(w,b), grad_weight được kiểm tra bằng [L(w+h,b)−L(w−h,b)]/(2h). Giữ nguyên b. Grad_bias kiểm tra bằng [L(w,b+h)−L(w,b−h)]/(2h), giữ nguyên w.

Nếu đổi cả w,b cùng lúc, phép tính đo sự thay đổi theo một hướng phối hợp, không còn là từng đạo hàm riêng. Vì thế hãy ghi rõ cặp tham số ở từng lần gọi loss.

## Tại sao không chọn h nhỏ vô hạn trong máy tính

Số thực máy tính có độ chính xác hữu hạn. h quá lớn khiến xấp xỉ chưa đủ cục bộ; h quá nhỏ làm hai giá trị hàm gần nhau đến mức phép trừ mất độ chính xác. Trong ví dụ nhỏ có thể bắt đầu h=1e−5, rồi so thêm vài mức h.

Đối chiếu bằng sai số tuyệt đối và tương đối phù hợp thang số; không yêu cầu hai float bằng nhau từng bit. Nếu lệch lớn có hệ thống, xem lại dấu, hệ số 2, phép chia số mẫu và shape dữ liệu trước.

## Luồng áp dụng

Chọn một bộ tham số và dữ liệu nhỏ; tính gradient công thức; tính sai phân độc lập; đối chiếu từng thành phần; chỉ dùng vào vòng học sau khi các kết quả phù hợp. `example.py` và `case_study.py` của phần này minh họa việc đó.

Sai phân cần nhiều lần tính hàm nên hữu ích để kiểm tra trên bài nhỏ, không phải cách hiệu quả để huấn luyện mạng hàng triệu tham số. Autograd ở PyTorch sẽ học sau; hiểu kiểm tra số giúp bạn đánh giá cả code tự viết lẫn kết quả thư viện.

## Tự làm

**05.05A.** Viết bốn cặp tham số dùng kiểm tra hai gradient tại w=2,b=1 với h=0.001.

**05.05B.** Nếu gradient công thức và sai phân khác nhau, có thể kết luận ngay công thức sai không? Nêu hai thứ cần kiểm tra.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự thiết kế phép đối chiếu số cho từng gradient và giải thích tại sao h cần hữu hạn, phù hợp.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/04-partial-derivatives-and-gradients.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/01-loss-functions.md)
