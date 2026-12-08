# Bài 06.01 — Loss: chọn cách đo sai sau khi đã hiểu hàm số

## Dự đoán và giá trị thật là hai phía để đối chiếu

Với ba ngày train, số bàn x=[1,2,3], số suất thật y=[3,5,8]. Quy tắc A dùng 2x+1, dự đoán [3,5,7]. Sai số dự đoán trừ thật là [0,0,−1]. Dấu âm nói dự báo thiếu, không có nghĩa lỗi “tốt hơn” số dương.

Nếu hai mẫu sai −2 và +2, tổng có dấu bằng 0 dù cả hai sai. Cần một quy tắc chấm mức sai phù hợp, gọi là loss. Trong bài này, loss vừa được dùng để so quy tắc vừa làm mục tiêu cho tối ưu ở các bài tiếp theo.

## MAE và MSE xây từ từng mẫu

MAE lấy trung bình trị tuyệt đối; MSE lấy trung bình bình phương. Với A, cả hai bằng 1/3. Quy tắc B=x+1 cho [2,3,4], sai số [−1,−2,−4], MAE=7/3 và MSE=(1+4+16)/3=7.

MSE phạt lỗi lớn mạnh hơn: hai bộ sai số [0,4] và [2,2] cùng MAE=2 nhưng MSE lần lượt 8 và 4. Chọn metric gắn với cách coi trọng lỗi. Không so trực tiếp một số MAE với một số MSE vì đơn vị khác nhau: nếu y là suất ăn, MSE có đơn vị suất².

Lấy trung bình giúp lặp nguyên bộ dữ liệu không làm điểm gấp đôi. Nhưng hai tập khác phân bố vẫn cần diễn giải thận trọng; chia n không làm mọi phép so sánh trở nên tương đương.

## Loss cho xác suất phân loại

Nếu model gán p cho nhãn đúng, một loss thường gặp là −ln(p). p=1 cho 0; p=0.5 cho khoảng 0.693; p=0.1 cho khoảng 2.303. Tự tin vào nhãn sai bị phạt nặng. Với nhãn nhị phân y∈{0,1}, cross-entropy là −[y ln(p)+(1−y)ln(1−p)], hiểu theo các nhánh tương ứng của y.

Công thức log ở biên cần xử lý số học phù hợp; thư viện thường dùng cách tính ổn định từ logits. Ở đây chỉ cần hiểu và tính tay khi 0<p<1, chưa cần viết lại toàn bộ loss phân loại.

## Áp dụng

Trên các ngày lịch sử, chấm các dự đoán với y đã biết. Với một ngày mới chưa có y, chỉ dự đoán, chưa tính loss. MAE/MSE không nói đủ mọi chi phí thiếu hay dư suất; quyết định vận hành còn là bước riêng. Chương trình `loss_case_study.py` in toàn bộ bảng so hai quy tắc.

## Tự làm

**06.01A.** Với y=[2,4], prediction=[1,7], tính MAE và MSE.

**06.01B.** Model gán xác suất 0.8 và 0.2 cho nhãn đúng. Cái nào có −ln(p) thấp hơn? Tính gần đúng.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được loss từ từng mẫu, giải thích lựa chọn phép đo và phân biệt chấm lịch sử với dự đoán chưa có nhãn.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/05-numerical-gradient-checks.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/02-gradient-descent-step.md)
