# Bài 06.04 — Fine-tuning: mở học thêm các lớp có chủ đích

## Sau khi head đã có một mốc

Có thể bắt đầu từ head-only, đo validation, rồi mở một phần backbone để thích nghi sâu hơn. Đây là một chiến lược, không bắt buộc mọi bài. Khi mở thêm layer, requires_grad của chúng phải bật và optimizer phải quản lý các parameter đó.

Nếu optimizer ban đầu chỉ nhận head.parameters(), việc bật gradient cho layer4 không tự thêm layer4 vào optimizer. Cần tạo lại optimizer hoặc thêm param group theo thiết kế; lưu ý trạng thái optimizer cũ có thể thay đổi khi tạo lại.

## Learning rate và mode

Có thể đặt lr nhỏ hơn cho backbone và lớn hơn cho head, ví dụ hai param groups. Các con số chỉ là điểm thử, không phải cấu hình tối ưu được bảo đảm. Mở toàn bộ weights với bước quá lớn có thể làm mất biểu diễn có ích đã học.

Chọn chính sách train/eval của BatchNorm theo lượng dữ liệu và thiết kế. Không bê nguyên set_head_training_mode từ lab head-only sang fine-tuning rồi mong mọi lớp tự học đúng hành vi mới.

## So sánh công bằng

Head-only và fine-tune phải dùng cùng split/mục tiêu đánh giá thích hợp, ghi số tham số trainable, epochs, lr, thời gian và nguồn weights. Thử một thay đổi mỗi lượt để đọc nguyên nhân.

Nếu fine-tune không thắng head-only, có thể dữ liệu ít, domain mismatch, cấu hình chưa hợp hoặc đo dao động. Không chọn model phức tạp chỉ vì đã tốn nhiều thời gian train. Chốt trên dữ liệu phát triển rồi giữ test cho phương án cuối.

## Tự làm

**06.04A.** Bật requires_grad cho layer4 nhưng optimizer chỉ chứa fc thì layer4 có được optimizer cập nhật không?

**06.04B.** Có nên tune head-only/fine-tune bằng cách chấm test mỗi lượt rồi chọn số cao nhất không?

[Lời giải theo mã 06.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Mô tả được điều kiện thật sự để một layer được fine-tune.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/03-pretrained-preprocessing.md) · [Bài tiếp](../../06-transfer-learning/lessons/05-design-a-transfer-experiment.md)
