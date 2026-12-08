# Bài 06.05 — Thiết kế một thí nghiệm transfer có thể tin được

## Câu hỏi trước khi tải model

Bạn muốn phân loại loại ảnh nào, dữ liệu mới có bao nhiêu lớp và miền ảnh có giống nguồn pretrained không? Kích thước model, bộ nhớ và độ trễ có phù hợp máy/API không? Những câu hỏi này quyết định ứng viên, không chỉ một bảng accuracy trên ImageNet.

Một bảng thí nghiệm có thể có baseline đơn giản, mạng nhỏ từ đầu, pretrained head-only và fine-tune một phần. Chưa cần chạy mọi phương án cùng lúc. Ghi tiêu chí lựa chọn từ đầu, rồi phân tích validation và chi phí.

## Phân biệt ba mức bằng chứng

Forward chạy được chứng minh shape/thiết bị tương thích. Một bước update và so states chứng minh đường học/freeze hoạt động. Báo cáo trên dữ liệu độc lập sau lựa chọn mới là bằng chứng về chất lượng dự đoán trong miền được đánh giá.

Lab phần này chủ yếu đạt hai mức đầu. Không lấy loss của bốn ảnh sau một step để công bố model đã transfer tốt. Một số weights cần tải lần đầu; cache giúp chạy lại, nhưng nguồn và enum weights vẫn phải được ghi.

## Chuyển sang dữ liệu thật

Dùng thư mục ảnh/manifest có nhãn rõ, split theo nhóm/thời gian khi cần, transform đúng và kiểm tra ảnh lỗi. Đừng dùng test để sửa crop/augmentation rồi tiếp tục coi cùng test chưa từng được xem.

Nếu pretrained không đem lại lợi ích đủ rõ, mạng nhỏ hơn có thể hợp vận hành hơn. Kết luận cần nêu kích thước tập và điều kiện thí nghiệm, không áp thành thứ hạng cho mọi bài ảnh.

## Tự làm

**06.05A.** Một bước train head trên 4 ảnh có đủ công bố chất lượng transfer learning không?

**06.05B.** Cần ghi những gì để phân biệt hai lần thử dùng cùng tên ResNet18?

[Lời giải theo mã 06.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt kiểm tra cơ chế với kết luận chất lượng của một thí nghiệm transfer.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md) · [Bài tiếp](../../07-image-project/lessons/01-task-and-data-contract.md)
