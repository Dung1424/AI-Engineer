# Bài 06.01 — Pretrained và transfer learning là gì

## Bắt đầu từ tham số đã học

Train from scratch khởi tạo weights theo quy tắc ban đầu rồi học từ dữ liệu của bạn. Pretrained weights là bộ tham số đã được học ở một nhiệm vụ/dataset trước. Transfer learning tận dụng những gì đã học đó cho nhiệm vụ mới, chẳng hạn backbone ảnh rồi thay head phân loại.

`resnet18(weights=None)` chỉ tạo kiến trúc với khởi tạo mới; không phải đã dùng model pretrained. `resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)` mới yêu cầu bộ weights được nêu. Tên kiến trúc và nguồn weights là hai thông tin cần ghi riêng.

## Vì sao có thể hữu ích

Biểu diễn ảnh đã học có thể cung cấp điểm bắt đầu tốt khi dữ liệu mới ít hơn. Nhưng miền ảnh hoặc mục tiêu khác xa có thể làm lợi ích giảm. Cần so bằng validation, chi phí và baseline thay vì tin rằng weights có sẵn luôn thắng.

ResNet18 ở lab dùng RGB và head gốc cho 1,000 lớp nguồn. Nhiệm vụ chữ số mới có 10 lớp nên thay head; đó không phải chỉ đổi tên nhãn trên 1,000 logits cũ. Lớp mới vẫn cần học từ nhãn mới.

## Hai chế độ lab được gọi đúng tên

Mặc định lab không tải weights: nó kiểm tra shape và cơ chế freeze/head bằng khởi tạo ngẫu nhiên. Chạy `--pretrained` mới tải hoặc nạp cache weights thật. Cả hai chỉ làm một bước trên vài mẫu để kiểm tra đường học; chưa phải phép đánh giá chất lượng transfer learning hoàn chỉnh.

Project cuối chặng vẫn dùng TinyCNN từ đầu để chạy offline. Khi triển khai một thí nghiệm transfer thật, giữ split, tiêu chí lựa chọn và preprocessing riêng phù hợp backbone.

## Tự làm

**06.01A.** Gọi resnet18(weights=None) có nghĩa đã dùng kiến thức pretrained không?

**06.01B.** Thay head 1,000 lớp thành 10 lớp có cần học head mới không?

[Lời giải theo mã 06.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt kiến trúc, nguồn weights và một phép transfer thật.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/05-augmentation-and-image-splits.md) · [Bài tiếp](../../06-transfer-learning/lessons/02-freeze-backbone-train-head.md)
