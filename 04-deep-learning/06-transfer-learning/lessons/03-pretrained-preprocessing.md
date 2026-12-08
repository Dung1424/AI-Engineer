# Bài 06.03 — Preprocessing của pretrained cũng là giao ước

## Dùng phép biến đổi đúng bộ weights

Bộ ResNet18 IMAGENET1K_V1 đi kèm weights.transforms(): resize theo cạnh ngắn 256, center crop 224, đưa RGB về [0,1] rồi normalize theo mean/std riêng từng kênh. Dùng helper của weights giúp giữ đúng recipe đã công bố thay vì đoán từ TinyCNN.

Mean là [0.485,0.456,0.406], std=[0.229,0.224,0.225]. Một pixel đỏ có giá trị sau ToTensor 0.485 sẽ thành 0 ở kênh đỏ. Không chia pixel cho 255 hai lần; không áp normalizer xám 0.5 vào ba kênh rồi coi như cùng giao ước.

## Số kênh và nhiệm vụ mới

Ảnh xám chuyển thành RGB bằng cách lặp biểu diễn kênh có thể đưa được vào backbone ba kênh. Nó không tạo thêm thông tin màu thật. Resize ảnh chữ số 8×8 lên 224×224 cũng không tạo chi tiết quan sát mới; đây là sự phù hợp giao diện đầu vào, chưa chứng minh tính phù hợp thống kê.

Augmentation train có thể khác deterministic eval transforms, nhưng phải hợp nhiệm vụ và nhất quán các bước quan trọng như normalization. Không mặc định một center crop luôn giữ đối tượng cần phân loại trong ảnh của bạn.

## Áp dụng

Ghi tên enum weights và preprocessing vào thí nghiệm/artifact. Thay head không có nghĩa mọi preprocessing của backbone đều bỏ đi. Nếu đổi recipe, xem đó là một cấu hình cần đánh giá.

Lab gọi weights.transforms() khi dùng pretrained; chế độ structural offline dùng cùng hình dạng recipe để kiểm tra đường dữ liệu nhưng không tuyên bố đã có biểu diễn học từ ImageNet.

## Tự làm

**06.03A.** Chuyển ảnh xám sang RGB bằng lặp kênh có bổ sung thông tin màu thật không?

**06.03B.** Pixel kênh đỏ sau ToTensor=0.485, normalize mean=0.485,std=0.229 cho bao nhiêu?

[Lời giải theo mã 06.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Gắn weights với preprocessing cụ thể và không trộn recipe hai model.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/02-freeze-backbone-train-head.md) · [Bài tiếp](../../06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md)
