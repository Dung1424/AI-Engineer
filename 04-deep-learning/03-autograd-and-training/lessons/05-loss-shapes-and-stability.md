# Bài 03.05 — Loss, nhãn và ổn định số: những lỗi rất dễ gặp

## Kiểm tra giao ước trước khi nhìn thuật toán

CNN chữ số trả logits [N,10], target [N] long. Với một ảnh, vẫn giữ logits [1,10], target [1]. Nhãn phải từ 0 tới 9; dùng nhãn 10 gây lỗi vì chỉ số lớp ngoài phạm vi. Không giảm shape tùy ý bằng squeeze rồi hy vọng loss hiểu.

Nếu dự báo nhị phân một logit, BCEWithLogitsLoss nhận target float cùng shape, không dùng công thức 10 lớp của project một cách máy móc. Nếu hồi quy, không ép y thật thành long chỉ để code hết báo dtype.

## Vì sao không tính exp lớn bằng tay trong loop thật

Logits [1000,1001] có chênh lệch chỉ 1 nhưng exp trực tiếp có thể overflow. Trừ max trước softmax giữ cùng phân bố và tránh exp quá lớn; các loss tích hợp dùng cách tính ổn định tương ứng. Không dùng softmax rồi log trực tiếp nếu một xác suất có thể làm tròn về 0.

Với logits [0,ln(3)] và nhãn 1, CE≈0.288 như bài đầu. Dùng logits đã softmax làm input CE sẽ tính một phép khác, dù chương trình vẫn có thể chạy.

## Phát hiện vấn đề sớm

In min/max, kiểm tra finite của input/loss/gradient và xác nhận labels. Nếu NaN, thử một batch CPU float32, lr nhỏ hơn có chủ đích và tìm phép tính đầu tiên hỏng. Không che NaN bằng thay thành 0 rồi coi model đã học đúng.

Bắt đầu bằng loss chuẩn của framework và số học đơn giản, rồi mới thử mixed precision hoặc custom loss sau khi đã có mốc hoạt động đáng tin.

## Tự làm

**03.05A.** Logits [1,10] có target [1] chứa giá trị 10 có hợp lệ không?

**03.05B.** Softmax([1000,1001]) có khác softmax([0,1]) về mặt toán không?

[Lời giải theo mã 03.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Kiểm tra đúng shape/dtype/range và hiểu vì sao dùng loss tích hợp ổn định.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/04-full-training-loop.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/01-train-eval-and-inference.md)
