# Bài 05.03 — Chain rule: truyền độ nhạy qua các bước

## Đầu ra phép trước là đầu vào phép sau

Đặt h(x)=2x+1, g(t)=t². Hàm cuối f(x)=g(h(x))=(2x+1)². Với x=1, giá trị trung gian h=3, đầu ra f=9. Muốn biết f nhạy với x thế nào, cần đi qua cả hai mắt xích.

Khi x tăng δ nhỏ, h tăng 2δ. Tại h=3, g có đạo hàm 2h=6, nên g tăng xấp xỉ 6×(2δ)=12δ. Đạo hàm cuối tại x=1 bằng 12.

## Viết thành quy tắc

$$
f'(x)=g'(h(x))h'(x).
$$

Đọc: lấy độ nhạy hàm ngoài **tại giá trị trung gian hiện tại**, nhân độ nhạy hàm trong. Với ví dụ, f'=2(2x+1)×2=4(2x+1).

Kiểm tra bằng cách khai triển f=4x²+4x+1, đạo hàm 8x+4. Hai biểu thức bằng nhau. Cách kiểm tra độc lập giúp tránh lỗi quên hệ số của hàm trong.

## Bài toán sai số một mẫu

Giả sử prediction=wx+b, error=prediction−y, loss=error². Giữ x,y,b cố định và chỉ đổi w. Prediction nhạy theo w bằng x; error nhạy theo prediction bằng 1; loss nhạy theo error bằng 2error. Nhân dọc chuỗi được 2error×1×x.

Bạn chưa cần học toàn bộ thuật toán backpropagation. Đây là một đường truyền độ nhạy đơn giản để chuẩn bị đạo hàm riêng. Nếu một biến góp vào đầu ra qua nhiều nhánh, tổng đóng góp các nhánh phải được cộng.

## Áp dụng

Trong chương trình, ghi giá trị trung gian khi tính xuôi, rồi dùng các độ nhạy tương ứng khi tính ngược. Nối các lớp model cũng là nối các hàm. Điều quan trọng là nhận đúng hàm ngoài/hàm trong, thứ tự xử lý và giá trị tại đó đạo hàm được đánh giá.

Thử một số nhỏ bằng khai triển hoặc sai phân trước khi tin một công thức dài. Chain rule phải là công cụ giải thích tác động qua nhiều bước, không chỉ là một dòng cần học thuộc.

## Tự làm

**05.03A.** Tính đạo hàm (3x+2)² tại x=0 bằng chain rule.

**05.03B.** Tính đạo hàm exp(2x) theo quy tắc hàm hợp. Vì sao không chỉ là exp(2x)?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự vẽ hoặc ghi chuỗi giá trị trung gian và tính độ nhạy một hàm hợp nhỏ.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/02-basic-derivative-rules.md) · [Bài tiếp](../../05-calculus/lessons/04-partial-derivatives-and-gradients.md)
