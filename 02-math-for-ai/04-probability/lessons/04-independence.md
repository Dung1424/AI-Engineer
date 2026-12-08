# Bài 04.04 — Độc lập khác với loại trừ nhau

## Biết một kết quả có đổi xác suất kết quả kia không

Tung xu cân bằng hai lần độc lập. Gọi A là lần đầu ngửa, B là lần sau ngửa. Biết lần đầu ngửa không làm lần sau đổi khỏi xác suất 1/2. Ta nói hai biến cố độc lập trong mô hình này.

Khi P(B)>0, độc lập có thể kiểm tra bằng P(A|B)=P(A). Một cách tương đương là P(A∩B)=P(A)P(B). Với hai lần tung, xác suất cả hai ngửa là 1/2×1/2=1/4.

## Độc lập cho phép nhân xác suất riêng

Tổng quát luôn có P(A∩B)=P(A)P(B|A). Chỉ khi độc lập mới thay P(B|A) bằng P(B). Nếu hai kết quả phụ thuộc, nhân bừa hai tỷ lệ riêng sẽ bỏ qua thông tin điều kiện.

Ví dụ túi có 2 bi đỏ, 1 bi xanh. Rút đỏ lần đầu có xác suất 2/3. Nếu không hoàn lại và biết lần đầu đỏ, lần sau đỏ chỉ còn 1/2. Xác suất cả hai đỏ là (2/3)×(1/2)=1/3, không phải (2/3)².

## Loại trừ nhau là không cùng xảy ra

Trong một lần tung, ngửa và sấp loại trừ nhau: giao rỗng. Biết đã ngửa thì xác suất sấp thành 0. Nếu cả hai biến cố có xác suất dương, chúng không độc lập.

Hai lần tung độc lập lại có thể cùng ngửa; đó không phải loại trừ nhau. Phân biệt này quyết định khi nào được cộng nhóm riêng và khi nào được nhân các xác suất riêng.

## Áp dụng

Khi mô hình hóa nhiều phép thử hoặc nhiều lỗi, đừng mặc định chúng độc lập chỉ vì có hai cột dữ liệu. Các lỗi có thể cùng do mạng hoặc một bước xử lý gây ra. Cần xem giả định và cách thu dữ liệu.

Ở mức nền, bạn đủ dùng khi biết đặt câu hỏi điều kiện và sửa phép tính giao. Các mô hình xác suất phức tạp hơn sẽ tiếp tục dựa trên ý tưởng này.

## Tự làm

**04.04A.** Hai lần tung xu độc lập: xác suất ít nhất một lần ngửa bằng bao nhiêu?

**04.04B.** Trong cùng một lần tung xúc xắc, A={1}, B={2}. Chúng loại trừ nhau và có độc lập không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Biết khi nào nhân các xác suất riêng và tạo được ví dụ phân biệt độc lập với loại trừ nhau.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/03-bayes-rule.md) · [Bài tiếp](../../04-probability/lessons/05-random-variables-and-distributions.md)
