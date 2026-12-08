# Bài 03.02 — Phương sai và độ lệch chuẩn: mức phân tán

## Mean bỏ sót phần phân tán

[4,4,4] và [2,4,6] cùng mean 4. Muốn phân biệt, lấy từng giá trị trừ mean. Dãy sau có độ lệch [−2,0,2]; cộng lại bằng 0 nên tổng độ lệch không đo được mức trải rộng.

Bình phương từng độ lệch được [4,0,4]. Tổng 8 chia số phần tử 3 cho phương sai mô tả bộ số: 8/3≈2.666667. Dãy [4,4,4] có mọi độ lệch bằng 0, nên phương sai 0.

$$
v=\frac1n\sum_{i=1}^{n}(x_i-\bar x)^2.
$$

Hãy đọc từ trong ra ngoài: tính mean, trừ từng phần tử, bình phương, cộng, chia n. Bình phương của tổng độ lệch sẽ luôn cho 0 và là phép tính khác.

## Vì sao lại lấy căn

Nếu dữ liệu đo bằng phút, độ lệch đo bằng phút, bình phương độ lệch đo bằng phút². Độ lệch chuẩn là căn phương sai nên trở về phút: √(8/3)≈1.632993.

Nó mô tả độ lớn phân tán theo quy tắc bình phương, không khẳng định mọi quan sát đều cách mean đúng 1.632993. Với dữ liệu lệch hoặc có ngoại lệ, vẫn cần xem phân bố từ bài trước.

## Đổi đơn vị ảnh hưởng ra sao

Nhân tất cả giá trị với 10 làm mean và độ lệch gấp 10, phương sai gấp 100, std gấp 10. Cộng cùng một số 5 vào mọi giá trị dịch mean lên 5 nhưng giữ các độ lệch, nên phương sai và std không đổi.

Ví dụ [2,4,6] thành [7,9,11], mean từ 4 thành 9, độ lệch vẫn [−2,0,2]. Đây là phép kiểm tra nhanh để nhận ra mình có đang tính độ lệch đúng không.

## Áp dụng

Dùng std để hiểu thang đo một cột, phát hiện cột hằng có std=0 và chuẩn bị chuẩn hóa. Bài này dùng chia n để mô tả bộ đang có. Khi muốn ước lượng phương sai tổng thể từ mẫu, mẫu số n−1 có mục đích khác; học riêng ở bài tiếp theo thay vì học thuộc hai công thức cùng lúc.

## Tự làm

**03.02A.** Tính phương sai chia n và std của [1,3,5].

**03.02B.** Cộng 100 vào mọi giá trị của [1,3,5] có đổi phương sai không? Nhân mọi giá trị với −2 thì sao?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được variance/std từng bước và dự đoán được tác động của dịch chuyển hoặc đổi thang đo.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/01-center-and-distribution.md) · [Bài tiếp](../../03-statistics/lessons/03-sampling-and-estimation.md)
