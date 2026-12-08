# Bài 03.04 — Ghép batch thành epoch và lịch sử học

## Một epoch có nhiều lần cập nhật

Với 1,077 mẫu train và batch 64, một epoch có 17 batch nếu không bỏ batch cuối. Sau 12 epoch có 204 optimizer step. Ở mỗi batch, network dùng weights hiện tại rồi cập nhật; không chờ đến cuối epoch mới học nếu loop của bạn step từng batch.

Train loss của epoch thường lấy tổng loss mỗi batch nhân số mẫu rồi chia tổng số mẫu. Nếu batch đầu có 4 mẫu loss mean 1 và batch cuối có 1 mẫu loss mean 5, epoch mean là (4*1+1*5)/5=1.8, không phải (1+5)/2=3.

## Viết loop có chỗ quan sát

Đầu epoch gọi model.train(). Mỗi batch zero_grad, forward, loss, backward, step; ghi `loss.item()` để log thay vì giữ cả graph nhiều batch. Sau epoch đánh giá validation trong chế độ phù hợp và lưu hai đường loss.

Trên train, weights thay đổi giữa batch và có thể có dropout; validation được chấm bằng một trạng thái model cố định và dropout tắt. Vì vậy so hai loss phải biết cách đo, không tự kết luận validation thấp hơn train là lỗi.

## Batch, epoch và thời gian không phải một đơn vị

Giảm batch_size có thể tăng số step mỗi epoch và thay đổi hành vi tối ưu. Tăng epoch nghĩa là nhìn lại train nhiều lượt, không tự tạo thêm dữ liệu độc lập. Nếu dùng gradient accumulation, số backward và số step còn có thể khác nhau; loop cơ bản của chặng chưa dùng accumulation.

Lab in loss trước/sau và weights trên dữ liệu nhỏ. Project tách train_epoch/evaluate/fit_model để bạn đọc được vòng trong và vòng ngoài riêng.

## Tự làm

**03.04A.** Hai batch kích thước 4 và 1, mean loss 1 và 5 có epoch mean loss bao nhiêu?

**03.04B.** 1,077 mẫu, batch 64, 12 epoch có bao nhiêu step nếu step mỗi batch?

[Lời giải theo mã 03.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết loop theo batch/epoch và tổng hợp loss đúng theo số mẫu.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/03-optimizer-and-training-step.md) · [Bài tiếp](../../03-autograd-and-training/lessons/05-loss-shapes-and-stability.md)
