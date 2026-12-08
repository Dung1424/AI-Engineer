# Bài 06.02 — Đóng băng backbone, chỉ học head

## Chọn tham số được cập nhật

Tạo backbone, đặt requires_grad=False cho các parameter đang có, rồi thay `model.fc=nn.Linear(512,10)`. Head mới mặc định có parameter cần gradient. Optimizer chỉ nhận model.fc.parameters() trong lab này để chính sách rõ ràng.

Head có 512*10+10=5,130 tham số. So với học toàn bộ ResNet18, số tham số được cập nhật ít hơn; backbone vẫn cần forward để tạo đặc trưng, nên không có nghĩa chi phí suy luận bằng 0.

## Freeze không chỉ một dòng

ResNet có BatchNorm. Nếu gọi model.train() cho cả mạng, running mean/variance có thể đổi dù parameter backbone không nhận gradient. Lab gọi model.eval(), sau đó model.fc.train(); như vậy backbone giữ hành vi eval, head mới học theo chính sách đã định.

Đây là một lựa chọn frozen feature extractor, không phải luật duy nhất cho mọi transfer learning. Nếu muốn cập nhật BatchNorm cho miền mới, phải thiết kế và đánh giá điều đó rõ ràng.

## Kiểm tra bằng số

Chụp state_dict trước step, sau step so mọi tensor ngoài fc để chắc cả parameters lẫn buffers không đổi. Kiểm tra head weights thật sự đổi. In số parameter trainable, không chỉ nhìn code thấy chữ “freeze”.

Lab có chế độ khởi tạo ngẫu nhiên để chạy offline và pretrained để dùng weights thật. Việc head thay đổi trong một bước chỉ chứng minh cơ chế cập nhật, không chứng minh model mới nhận diện tốt.

## Tự làm

**06.02A.** Head Linear(512,10) có bias có bao nhiêu tham số?

**06.02B.** Chỉ tắt requires_grad backbone có đủ để chắc mọi buffer của nó không đổi không?

[Lời giải theo mã 06.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Freeze được backbone và kiểm chứng chỉ head thay đổi theo chính sách.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/01-pretrained-and-transfer.md) · [Bài tiếp](../../06-transfer-learning/lessons/03-pretrained-preprocessing.md)
