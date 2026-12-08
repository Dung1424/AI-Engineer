# Bài 03.05 — Chuẩn hóa: fit trên train, áp dụng lại lúc dự đoán

## Một giá trị đang cách mean bao nhiêu std

Với một cột [1,2,3], mean=2, std chia n=√(2/3)≈0.816497. Chuẩn hóa z=(x−mean)/std cho [−1.224745,0,1.224745]. Số 0 nói đúng mức mean; số 1.224745 nói cao hơn mean chừng đó đơn vị std.

Cột mới có mean 0 và variance chia n bằng 1. Đây không phải ép mọi giá trị vào khoảng [−1,1]. Một quan sát mới x=4 cho z=(4−2)/0.816497≈2.449490 vẫn hợp lệ.

## Luồng chuẩn bị dữ liệu

Trong CSV suất ăn, chọn hai cột số bàn và số đơn giao. Chia train/validation/test trước, rồi chỉ dùng ba hàng train [[1,0],[2,0],[3,1]] để fit thống kê theo cột.

Mean là [2,1/3], std là [√(2/3),√(2/9)]. Ngày mới [4,1] trở thành [2.449490,1.414214]. Cần giữ cùng thứ tự hai cột khi lấy thống kê và khi áp dụng.

Fit là tính và lưu thống kê từ train. Transform là dùng lại thống kê đã lưu để biến đổi dữ liệu. Không tính mean/std riêng cho mỗi request: với một hàng, std sẽ bằng 0 và cách biểu diễn không còn so được với train.

## Những lỗi làm luồng sai

Dùng cả sáu ngày để fit thống kê sẽ lấy thông tin validation/test vào biểu diễn. Dùng vector chuẩn hóa cho bộ trọng số được thiết kế trên số đếm thô cũng sai ý nghĩa, dù shape vẫn khớp. Model và tiền xử lý phải được lưu, nạp và dùng cùng nhau.

Cột hằng có std=0; cần xử lý riêng, chẳng hạn bỏ cột nếu phù hợp hoặc dùng một chính sách rõ ràng. Không chia cho 0 rồi để nan đi tiếp.

Chuẩn hóa có thể giúp các thuật toán nhạy thang đo và việc tối ưu, nhưng không bắt buộc cho mọi model. Trong bài tối ưu cuối chặng, giữ dữ liệu thô để nhìn rõ phép tính; đây là một thí nghiệm riêng chứ không nối thẳng các vector z vào hệ số của ví dụ thô.

## Tự làm

**03.05A.** Train có mean=10, std=2. Biến đổi giá trị mới 14 và giải thích kết quả.

**03.05B.** Vì sao không được tính mean trên cả train và test trước khi đánh giá?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tách được fit và transform, áp dụng thống kê train cho mẫu mới và phát hiện cột hằng/nhầm thứ tự đặc trưng.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/04-correlation.md) · [Bài tiếp](../../04-probability/lessons/01-events-and-counting.md)
