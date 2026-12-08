# Bài 04.03 — Bayes: đảo điều kiện bằng các dữ kiện đủ

## Hai cách viết cùng một nhóm giao

Nhóm vừa spam vừa bị đánh dấu có thể đếm từ toàn bộ spam rồi lấy phần bị đánh dấu, hoặc từ toàn bộ cảnh báo rồi lấy phần spam. Vì cùng là nhóm giao:

$$
P(A\cap B)=P(B\mid A)P(A)=P(A\mid B)P(B).
$$

Chia cho P(B)>0 được P(A|B)=P(B|A)P(A)/P(B). Bayes là cách sắp xếp các đại lượng để đổi hướng điều kiện, không tạo thông tin còn thiếu.

## Mẫu số gồm cả cảnh báo đúng và cảnh báo nhầm

Với bảng email trước: prior=P(spam)=0.6, tỷ lệ phát hiện trong spam=2/3, tỷ lệ báo nhầm trong thư thường=0.25. Xác suất bị đánh dấu gồm hai nhóm không giao nhau:

P(cảnh báo)=(2/3)×0.6+0.25×0.4=0.5.

Phần vừa spam vừa cảnh báo là (2/3)×0.6=0.4. Chia 0.4/0.5 được 0.8. Đây là posterior, xác suất trong nhóm sau khi đã biết cảnh báo. Prior là tỷ lệ ban đầu trước thông tin đó.

## Tình huống sự kiện hiếm

Bộ phát hiện khác bắt đúng 90% spam và báo nhầm 10% thư thường. Trong 1,000 email, chỉ 1% spam: có 10 spam, 990 thư thường. Nó báo đúng 9 spam nhưng báo nhầm 99 thư thường. Nhóm cảnh báo có 108 thư, chỉ 9 spam: posterior=9/108≈8.33%.

Tỷ lệ bắt đúng cao chưa đủ để kết luận cảnh báo thường đúng. Nhóm thư thường đông tạo nhiều cảnh báo nhầm. Nếu tỷ lệ spam ban đầu đổi, kết quả sau cảnh báo cũng có thể đổi.

## Áp dụng

Dùng bảng đã có nhãn để hiểu ý nghĩa cảnh báo và so với một chính sách giả định. Chương trình `case_study.py` minh họa ngưỡng chất lượng nhóm 90% và chuyển kiểm tra thủ công khi chỉ đạt 80%. Đây là ngưỡng minh họa, không phải chuẩn áp dụng mọi nơi hoặc xác suất riêng từng email.

Luôn ghi ba dữ kiện prior, tỷ lệ phát hiện, tỷ lệ báo nhầm trước khi thay số. Nếu thiếu một đại lượng cần thiết, nói rõ chưa đủ thông tin thay vì đoán posterior.

## Tự làm

**04.03A.** Prior=0.5, tỷ lệ phát hiện=0.9, báo nhầm=0.1. Tính posterior sau cảnh báo.

**04.03B.** Với cùng bộ phát hiện nhưng prior=0.01, lập số đếm trên 1,000 phần tử và tính posterior.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính posterior từ bảng đếm hoặc Bayes và giải thích được ảnh hưởng của prior.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/02-conditional-probability.md) · [Bài tiếp](../../04-probability/lessons/04-independence.md)
