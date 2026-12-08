# Bài 01.04 — Hàm số và đồ thị: cùng một quy tắc ở hai cách nhìn

## Một đầu vào hợp lệ cho một đầu ra

f(x)=2x+1 nói rằng lấy x nhân 2 rồi cộng 1. f(0)=1, f(1)=3, f(2)=5. Ký hiệu f(2) là giá trị của hàm tại đầu vào 2, không phải f nhân 2.

Một hàm gắn mỗi đầu vào trong miền xác định với đúng một đầu ra. Hàm số không bắt buộc là đường thẳng: g(x)=x² cũng là một hàm. Với x=−2 và x=2, g đều cho 4; nhiều đầu vào cùng đầu ra vẫn hợp lệ.

Miền xác định là các giá trị được phép đưa vào. Với 1/x phải loại x=0. Với căn bậc hai thực của x phải có x≥0. Trong ứng dụng còn có giới hạn nghiệp vụ, chẳng hạn số bàn là số nguyên không âm.

## Đồ thị là tập các cặp đầu vào và đầu ra

Trục ngang ghi x, trục dọc ghi f(x). Điểm (2,5) nói x=2 cho đầu ra 5. Đặt các điểm (0,1), (1,3), (2,5) sẽ thấy chúng nằm trên một đường thẳng.

Khi x tăng từ 1 lên 3, đầu ra tăng từ 3 lên 7. Độ dốc bằng thay đổi đầu ra chia thay đổi đầu vào: (7−3)/(3−1)=2. Với đường thẳng y=wx+b, độ dốc là w, còn b là giá trị tại x=0.

Giữ b=1 và đổi w từ 2 sang 3: điểm tại x=0 vẫn là 1, đường dốc hơn. Giữ w=2 và đổi b từ 1 sang 4: mọi đầu ra tăng 3, độ dốc không đổi. Vẽ ba điểm cho mỗi quy tắc để tự nhìn ra sự khác biệt.

## Nối các hàm với nhau

Nếu f(x)=2x+1 và g(t)=t², nối chúng được g(f(x))=(2x+1)². Với x=2: f cho 5, rồi g cho 25. Đổi thứ tự thành f(g(2)) thì g cho 4, f cho 9. Hàm hợp là việc lấy đầu ra phép này làm đầu vào phép sau; thứ tự có ý nghĩa.

## Áp dụng vào dự báo

Biết 4 bàn đặt trước, quy tắc 2x+1 dự báo 9 suất. Dự báo là kết quả của quy tắc đang chọn, không phải số suất thực tế đã biết. Bài này chỉ cần đọc và thay đổi quy tắc. Cách chấm sai số và học hệ số sẽ học ở phần 06, khi bạn đã có các công cụ cần thiết.

## Tự làm

**01.04A.** Với f(x)=−x+4, tính tại x=0,2,5; giải thích dấu của độ dốc.

**01.04B.** Với f(x)=x+2, g(t)=3t, tính g(f(1)) và f(g(1)).

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc và vẽ được vài điểm của một hàm, giải thích độ dốc/phần nền và tính được hàm hợp đơn giản.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/03-solving-equations.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/05-powers-roots-and-logarithms.md)
