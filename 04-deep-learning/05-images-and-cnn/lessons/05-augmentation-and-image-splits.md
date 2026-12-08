# Bài 05.05 — Augmentation hợp lệ và cách chia dữ liệu ảnh

## Tạo biến thiên có giữ nhãn

Dịch nhẹ hoặc thay sáng có thể hợp bài toán nếu nhãn vẫn đúng. Lật ngang một chữ số có thể tạo hình không còn cùng ý nghĩa; xoay mạnh 6/9 có thể làm nhãn đổi. Augmentation không phải bộ kỹ thuật cứ bật hết sẽ tốt.

Chỉ áp biến đổi ngẫu nhiên phía train. Validation/test dùng biến đổi xác định theo giao ước đánh giá. Nếu chạy mỗi lần một crop ngẫu nhiên trên validation mà không có thiết kế rõ, score dao động và khó so phương án.

## Ảnh khác file chưa chắc độc lập

Hai crop từ cùng ảnh, nhiều frame cùng video hoặc nhiều ảnh cùng người có thể liên quan mạnh. Chia ngẫu nhiên theo file có thể đưa thông tin gần giống sang hai phía. Chọn đơn vị nhóm trước khi split theo mục tiêu sử dụng thực tế.

Project dùng random stratified split theo ảnh của sklearn digits; nó không chứng minh độc lập theo người viết. Khi chuyển sang chữ số của người dùng mới, cần dataset và split thể hiện đúng câu hỏi đó, không chỉ giữ nguyên seed cũ.

## Áp dụng

Project cố ý chưa thêm augmentation vào train để bạn có mốc đơn giản. Sau lần chạy đầu, thử một thay đổi hợp lý trên cùng train/validation, ghi lại cách biến đổi và lý do nhãn được giữ. Nếu đã dùng test errors để phát triển, cần đánh giá độc lập mới cho kết luận cuối.

Xem trực tiếp ảnh trước/sau, đừng chỉ kiểm tra transform chạy được. Cùng một phép biến đổi có thể hợp ảnh sản phẩm nhưng làm sai nhãn văn bản/số.

## Tự làm

**05.05A.** Horizontal flip có luôn là augmentation hợp lệ cho ảnh chữ số không?

**05.05B.** Nhiều frame của cùng video có thể chia ngẫu nhiên sang cả train/test mà vẫn bảo đảm độc lập không?

[Lời giải theo mã 05.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đề xuất augmentation có lý do và nhận diện leakage theo nguồn ảnh.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/04-build-a-small-cnn.md) · [Bài tiếp](../../06-transfer-learning/lessons/01-pretrained-and-transfer.md)
