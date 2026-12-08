# Bài 02.01 — Vector: tọa độ và tổ hợp tuyến tính

## Một đối tượng có nhiều đặc trưng

Một ngày có 3 bàn đặt trước và 1 đơn giao. Viết [3,1] theo thứ tự `[table_count, delivery_order_count]` để giữ cả hai thông tin. Vector hai chiều có hai tọa độ, không phải hai mẫu. Ba ngày sẽ là ba vector.

Trên mặt phẳng, [3,1] cũng là mũi tên đi từ (0,0) sang phải 3, lên 1. Cùng dãy số có hai cách nhìn: dữ liệu có thứ tự và dịch chuyển có hướng. Giữ hai cách nhìn giúp hiểu phép toán thay vì chỉ nhớ thao tác list.

## Cộng và nhân một số

[3,1]+[1,2]=[4,3]. Trong dữ liệu, cộng cùng loại ở cùng vị trí; trong hình học, đi theo mũi tên đầu rồi thêm mũi tên sau. Nhân 2 với [3,1] được [6,2], kéo dài gấp đôi mà giữ hướng. Nhân −1 đảo hướng thành [−3,−1].

Không thể đổi [3,1] thành [1,3] mà vẫn giữ ý nghĩa cũ. Khi ghép hai nguồn dữ liệu, cần thống nhất tên, thứ tự và đơn vị đặc trưng trước khi tính.

## Tổ hợp tuyến tính tạo gì

Chọn u=[1,0], v=[0,1]. 3u+2v=[3,2]: nhân mỗi vector với một số rồi cộng, gọi là tổ hợp tuyến tính. Thay hai hệ số có thể tới mọi vị trí trên mặt phẳng. Hai vector u,v vì thế là một cơ sở quen thuộc để mô tả tọa độ 2D.

Nếu chọn u=[1,2], v=[2,4], v đã bằng 2u. Mọi tổ hợp au+bv=(a+2b)u chỉ đi trên một đường, không đi khắp mặt phẳng. Đây là trực giác về phụ thuộc tuyến tính; chưa cần học định nghĩa không gian vector trừu tượng.

## Áp dụng

Luồng biểu diễn dữ liệu là chọn đặc trưng, cố định thứ tự/đơn vị, biến mỗi đối tượng thành vector, rồi mới dùng các phép đo hoặc model. Số tọa độ khác nhau hoặc cùng số nhưng khác ý nghĩa đều phải được phát hiện trước phép tính.

Trong NumPy, `np.array([3,1])` có shape (2,). Cộng hai list Python bằng `+` chỉ nối list, nên `[3,1]+[1,2]` trong Python thường cho bốn phần tử. Dùng NumPy hoặc tự cộng từng cặp để thực hiện phép toán vector.

## Tự làm

**02.01A.** Tính 2[1,2]−[3,1] và diễn giải từng tọa độ.

**02.01B.** Hai vector [1,1] và [2,2] có cung cấp hai hướng độc lập trên mặt phẳng không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt mẫu với đặc trưng, thực hiện cộng/nhân vector và nhận ra một cặp vector cùng phương.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/06-sums-and-indices.md) · [Bài tiếp](../../02-linear-algebra/lessons/02-dot-product.md)
