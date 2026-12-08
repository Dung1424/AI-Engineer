# Bài 04.04 — Overfit, dropout, weight decay và learning rate

## Đọc hai đường loss trước

Train loss giảm liên tục nhưng validation loss giảm rồi tăng là dấu hiệu có thể overfit. Trước khi tăng regularization, kiểm tra split, dữ liệu hai phía, preprocessing và chất lượng nhãn. Một khoảng cách score không tự chứng minh nguyên nhân duy nhất.

Dropout tạo nhiễu có kiểm soát ở train bằng cách bỏ bớt activation. Weight decay là cơ chế kiểm soát tham số qua optimizer; ý nghĩa chi tiết phụ thuộc optimizer, ví dụ AdamW tách weight decay khỏi một số cách thêm L2 vào gradient. Không coi mọi cách khai báo đều hoàn toàn tương đương.

## Có thể làm gì theo bằng chứng

Nếu mạng quá lớn so với train, thử mạng nhỏ hơn. Nếu dữ liệu thiếu biến thiên hợp lệ, thử augmentation chỉ phía train. Dùng checkpoint tốt nhất để tránh mặc định epoch cuối. Mỗi thay đổi cần so bằng validation và cùng baseline, không thử tất cả trên test rồi giữ số đẹp nhất.

Learning rate điều khiển bước cập nhật, không đồng nghĩa mức regularization. Một scheduler thay đổi lr theo epoch hoặc tín hiệu đã định; nếu dùng ReduceLROnPlateau thì lấy tín hiệu validation phù hợp, không dùng test để điều khiển.

## Giới hạn của ví dụ

CNN nhỏ của project có dropout 0.1 và Adam lr 0.001 cố định. Đây là cấu hình học tập, chưa là kết quả một chiến dịch tuning. Đọc các đường cong và vài lỗi trước khi đề xuất thêm optimizer/scheduler.

Không trộn nhiều thay đổi rồi gán toàn bộ cải thiện cho một yếu tố. Ghi cấu hình, seed và tiêu chí lựa chọn để phép so có thể đọc lại.

## Tự làm

**04.04A.** Tăng dropout có chắc tăng validation accuracy không?

**04.04B.** Có nên giảm learning rate dựa vào test loss từng epoch không?

[Lời giải theo mã 04.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đề xuất một thay đổi có giả thuyết thay vì thêm kỹ thuật tùy ý.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/03-debug-with-one-batch.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/05-device-memory-and-reproducibility.md)
