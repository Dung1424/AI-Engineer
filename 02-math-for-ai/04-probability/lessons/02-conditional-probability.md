# Bài 04.02 — Xác suất có điều kiện: đổi nhóm ở mẫu số

## Biết thêm thông tin thu hẹp nhóm đang xét

Có 100 email: 60 spam, 40 thư thường. Bộ phát hiện đánh dấu 40 spam và 10 thư thường. Như vậy có 50 email bị đánh dấu, 40 trong số đó thực sự spam.

Chọn ngẫu nhiên một email trong tất cả: P(spam)=60/100=0.6. Nếu biết email đã bị đánh dấu, chỉ xét nhóm 50 email đó: P(spam | bị đánh dấu)=40/50=0.8. Dấu gạch đứng đọc là “biết rằng”.

Đảo câu hỏi: trong 60 spam thật có 40 bị đánh dấu, nên P(bị đánh dấu | spam)=40/60=2/3. Hai câu có cùng tử số nhưng khác mẫu số, nên không thể đổi chỗ.

## Từ đếm sang công thức

P(spam và bị đánh dấu)=40/100=0.4. P(bị đánh dấu)=50/100=0.5. Chia hai tỷ lệ cho nhau:

$$
P(A\mid B)=\frac{P(A\cap B)}{P(B)}=\frac{0.4}{0.5}=0.8.
$$

Công thức này yêu cầu P(B)>0. Nhóm B rỗng thì tỷ lệ trong nhóm không xác định; không tự cho bằng 0.

## Áp dụng vào đọc cảnh báo

Nếu hỏi bộ phát hiện bỏ sót bao nhiêu spam, mẫu số cần là spam thật. Nếu sắp xử lý nhóm bị cảnh báo, mẫu số cần là nhóm nhận cảnh báo. Đọc đúng mẫu số là điều kiện trước khi nói hệ thống “đúng 80%”.

Một tỷ lệ của nhóm không tự trở thành xác suất riêng của mọi phần tử trong nhóm. Các email có thể rất khác nhau; để gán xác suất từng email cần model và cách kiểm tra phù hợp. Ở đây chỉ đang tính tỷ lệ trong bảng đã biết nhãn.

Trước mỗi phép chia, viết câu hoàn chỉnh bằng tiếng Việt, khoanh nhóm điều kiện rồi đếm trong nhóm đó. Việc này quan trọng hơn học thuộc vị trí chữ A và B.

## Tự làm

**04.02A.** Trong 20 thư bị cảnh báo có 15 spam. Tính P(spam | cảnh báo). Có suy ra P(cảnh báo | spam) chỉ từ hai số đó được không?

**04.02B.** Xúc xắc cân bằng, biết số ra lớn hơn 3. Xác suất số chẵn là bao nhiêu?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn đúng mẫu số và giải thích được vì sao đảo điều kiện làm đổi câu hỏi.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/01-events-and-counting.md) · [Bài tiếp](../../04-probability/lessons/03-bayes-rule.md)
