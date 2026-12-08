# Bài 04.01 — train, eval và no_grad là những công tắc khác nhau

## Ba việc dễ nhầm

`model.train()` bật hành vi huấn luyện của các lớp như Dropout và BatchNorm. `model.eval()` đổi các hành vi đó sang đánh giá; nó không tự tắt autograd. `torch.no_grad()` hoặc `torch.inference_mode()` tắt theo dõi gradient trong phạm vi suy luận phù hợp; chúng không tự gọi eval cho model.

Dropout ở train bỏ ngẫu nhiên một phần activation theo cấu hình và scale phần còn lại theo quy ước. Ở eval, dropout thông thường không bỏ ngẫu nhiên như khi train. Nếu quên eval, cùng ảnh có thể ra score khác giữa các lần gọi.

## BatchNorm còn có trạng thái ngoài weights

BatchNorm có running mean/variance là buffer. Đặt requires_grad=False cho weight không tự ngừng cập nhật những buffer này khi lớp vẫn ở train. Đó là lý do khi đóng băng backbone, ta có thể cần giữ backbone ở eval, không chỉ tắt gradient của tham số.

Project từ đầu chưa dùng BatchNorm, nhưng lab và phần transfer cho bạn thấy khác biệt. `state_dict` chứa cả parameter và buffer được đăng ký để lưu trạng thái inference đầy đủ hơn chỉ một list weights.

## Luồng đánh giá đúng

Gọi model.eval(), vào inference_mode, chạy forward và tính metric; không backward, không optimizer.step. Kết thúc validation rồi quay lại epoch train phải gọi model.train() lại theo chính sách của model. Với backbone frozen, chính sách có thể là backbone eval và head train.

Test của project chụp trạng thái trước/sau evaluate để chứng minh weights và running statistics không đổi. Việc không có gradient vẫn chưa đủ nếu bạn để các lớp trạng thái ở mode không phù hợp.

## Tự làm

**04.01A.** model.eval có tự tắt gradient không?

**04.01B.** Đóng băng parameter của BatchNorm có chắc running_mean không đổi nếu vẫn train mode không?

[Lời giải theo mã 04.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Kết hợp mode và gradient context đúng cho train, validation, inference.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/05-loss-shapes-and-stability.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/02-metrics-and-checkpoints.md)
