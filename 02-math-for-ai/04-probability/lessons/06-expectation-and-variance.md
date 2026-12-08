# Bài 04.06 — Kỳ vọng: trung bình theo xác suất

## Các giá trị không phải lúc nào cũng có trọng số bằng nhau

X nhận 0 với xác suất 0.8 và 1 với xác suất 0.2. Nếu chỉ lấy (0+1)/2=0.5, ta đã giả định hai giá trị đồng xác suất. Kỳ vọng lấy trung bình theo các trọng số xác suất: E[X]=0×0.8+1×0.2=0.2.

X không thể nhận 0.2 trong một lần thử. Kỳ vọng mô tả mức trung bình của phân phối, không phải kết quả chắc chắn hoặc phổ biến nhất. Trong nhiều phép thử độc lập cùng phân phối, trung bình thực nghiệm có xu hướng gần kỳ vọng; một mẫu nhỏ vẫn có thể lệch nhiều.

Với các giá trị v_j có xác suất p_j và tổng p_j=1:

$$
E[X]=\sum_j p_jv_j.
$$

## Phương sai cũng là một kỳ vọng

Lấy bình phương độ lệch khỏi E[X], rồi lấy trung bình theo xác suất. Với ví dụ trên, variance=(0−0.2)²×0.8+(1−0.2)²×0.2=0.032+0.128=0.16. Std=√0.16=0.4.

So với thống kê mẫu ở phần 03, thao tác vẫn là trung bình độ lệch bình phương. Khác biệt là trọng số lấy từ phân phối đang giả định, thay vì mặc định mỗi quan sát trong bảng có trọng số 1/n.

## Nối mẫu với tổng thể

Tổng thể cho 0 hoặc 2 đồng xác suất có E[X]=1 và variance=1. Một mẫu [0,0] có mean 0 nhưng kỳ vọng tổng thể vẫn là 1; dữ liệu quan sát không bắt buộc khớp phân phối chính xác trong mỗi lần lấy mẫu.

Đây là lý do phải phân biệt đại lượng của mẫu và tham số của phân phối. Mình thường chỉ có mẫu, dùng nó để ước lượng, rồi kiểm tra mức bất định thay vì coi kết quả mẫu là sự thật tuyệt đối của mọi trường hợp.

## Áp dụng

Dùng kỳ vọng khi các kết quả có độ thường gặp khác nhau và cần một giá trị bình quân có trọng số. Trong ML, loss trung bình trên dữ liệu là một cách thực nghiệm để xấp xỉ mức lỗi của quá trình tạo dữ liệu, nếu mẫu phù hợp. Liên hệ đó không làm mất nhu cầu đánh giá trên dữ liệu giữ riêng.

## Tự làm

**04.06A.** X nhận 0,10 với xác suất 0.9,0.1. Tính kỳ vọng và giá trị thường gặp nhất.

**04.06B.** X nhận 1 hoặc 3 đồng xác suất. Tính kỳ vọng, variance và std.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính kỳ vọng/variance cho một phân phối rời rạc nhỏ và phân biệt chúng với giá trị của một mẫu.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/05-random-variables-and-distributions.md) · [Bài tiếp](../../05-calculus/lessons/01-rates-and-limits.md)
