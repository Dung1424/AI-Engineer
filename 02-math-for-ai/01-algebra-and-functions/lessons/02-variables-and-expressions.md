# Bài 01.02 — Biến và biểu thức: đọc công thức thành thao tác

## Tên đại lượng giúp không phải viết lại cùng phép tính

Một dịch vụ có phí cố định 10 đơn vị và phí sử dụng 4 đơn vị cho mỗi giờ. Dùng x cho số giờ và c cho tổng phí: c=4x+10. Với x=3, làm phép nhân 4×3 trước rồi cộng 10, được c=22.

Biến là tên cho đại lượng; biểu thức là cách kết hợp các giá trị bằng phép toán. `4x+10` chưa phải một số cụ thể cho tới khi biết x. Trong toán 4x nghĩa là 4 nhân x; Python phải viết `4 * x`.

Khi dùng quy tắc cho nhiều người, x đổi theo từng người nhưng 4 và 10 vẫn giữ nguyên. Sau này ta gọi những hệ số có thể lựa chọn của quy tắc là tham số. Phân biệt việc đổi đầu vào với việc đổi quy tắc ngay từ đây.

## Biến đổi biểu thức là giữ nguyên giá trị

3(x+2)=3x+6 vì mỗi phần trong tổng đều được nhân 3. Thử x=4: vế trái 3×6=18; vế phải 12+6=18. Đây là tính phân phối, không phải mẹo tùy ý di chuyển số.

Tương tự, 2x+3x=(2+3)x=5x vì cả hai cùng là số lần lấy x. Nhưng x+x² không gộp thành 2x²: x và x² là hai lượng khác nhau. Với x=3, x+x²=12, còn 2x²=18.

Dấu bằng trong một đẳng thức nói hai vế cùng giá trị. Trong Python, `x = 3` là gán tên x cho giá trị 3; `x == 3` mới là kiểm tra bằng nhau. Hai cách viết có mục đích khác nhau.

## Giữ đơn vị khi thay số

Trong ví dụ, x đo bằng giờ, hệ số 4 đo bằng đơn vị phí/giờ, nên 4x đo bằng đơn vị phí và cộng được với phí cố định 10. Nếu đổi x sang phút, hệ số phải đổi thành 4/60 đơn vị phí/phút. Giữ nguyên 4 rồi đưa số phút vào sẽ làm kết quả sai gấp 60 lần phần biến đổi.

## Áp dụng vào chương trình

Nhận `duration_hours`, kiểm tra đơn vị, tính `hourly_rate * duration_hours + base_fee`, rồi trả kết quả có nhãn đơn vị. Công thức gọn giúp chương trình dùng cùng một quy tắc nhiều lần. Một công thức được viết bằng code chưa có nghĩa đã huấn luyện AI; ở đây hệ số do người chọn.

## Tự làm

**01.02A.** Rút gọn 2(x+3)+x và tính tại x=4.

**01.02B.** Quy tắc y=5x+2 đang nhận x theo giờ. Nếu đầu vào là phút, hệ số nhân với số phút phải là bao nhiêu?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Thay số và rút gọn biểu thức mà vẫn giữ đúng ý nghĩa, thứ tự tính và đơn vị.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/01-numbers-and-ratios.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/03-solving-equations.md)
