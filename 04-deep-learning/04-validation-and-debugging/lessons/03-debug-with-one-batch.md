# Bài 04.03 — Debug bằng một batch rất nhỏ

## Trước khi chạy một đêm

Lấy 8–16 mẫu từ train, cố định chúng, tắt augmentation và thử cho mạng khớp nhóm nhỏ. Nếu model không giảm được loss trên nhóm đơn giản này, kiểm tra code, nhãn, loss, learning rate và khả năng biểu diễn trước khi thuê GPU lớn hơn.

Đây là bài kiểm tra đường học, không đo tổng quát hóa. Có thể cố tình học thuộc nhóm nhỏ để xác nhận optimizer có tác động. Sau đó vẫn phải quay lại split và quy trình đánh giá bình thường.

## Kiểm tra theo đường dữ liệu

Đầu tiên xem ảnh/nhãn có khớp không. Tiếp theo in shape/dtype/range; kiểm tra logits có finite không và loss dùng đúng target. Xem vài parameter có gradient và có đổi sau step không. Cuối cùng theo loss qua nhiều bước trên đúng batch đó.

Nếu loss đứng im, có thể lr quá nhỏ, parameters chưa vào optimizer, nhánh bị detach hoặc activation không truyền gradient. Nếu loss nổ, tìm input bất thường, overflow hoặc lr quá lớn. Đây là giả thuyết cần kiểm tra, không phải cứ mỗi dấu hiệu chỉ có một nguyên nhân.

## Những so sánh có ích

Một mạng 10 lớp đoán gần đều có CE quanh ln(10)≈2.303. Đây là mốc tham khảo khi logits gần nhau, không phải luật mọi loss lúc khởi tạo. Loss ngay gần 0 nhưng metric thấp gợi ý cần kiểm tra nhãn, phép đo hoặc leakage.

Lab tập trung một batch và in loss trước/sau, không yêu cầu đạt một accuracy tùy ý trên test. Khi sửa được nguyên nhân, ghi lại một ảnh/số liệu chứng minh thay đổi đã tác động đúng bước.

## Tự làm

**04.03A.** Overfit được 8 mẫu train có chứng minh model tốt trên dữ liệu mới không?

**04.03B.** Với logits 10 lớp đều bằng nhau, CE của một nhãn đúng xấp xỉ bao nhiêu?

[Lời giải theo mã 04.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tìm lỗi theo một batch và phân biệt kiểm tra đường học với đánh giá chất lượng.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/02-metrics-and-checkpoints.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/04-regularization-and-learning-rate.md)
