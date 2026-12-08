# Bài 05.04 — Ghép CNN hoàn chỉnh và đọc logits

## Kiến trúc nhỏ của project

Hai khối Conv→ReLU→MaxPool đưa ảnh [N,1,32,32] thành [N,16,8,8]. Classifier là Flatten→Linear(1024,32)→ReLU→Dropout(0.1)→Linear(32,10). Đầu ra [N,10] là logits cho chữ số 0–9.

Đếm tham số: conv đầu 80; conv sau 16*(8*3*3+1)=1,168; Linear đầu 1024*32+32=32,800; Linear cuối 32*10+10=330. Tổng 34,378 tham số. ReLU, pooling, Flatten và dropout ở cấu hình này không thêm weight/bias học được.

## Theo một ảnh tới quyết định

Model tạo 10 logits. Softmax trên trục lớp tạo 10 score cộng gần 1. Argmax chọn chỉ số lớn nhất, rồi ánh xạ qua danh sách classes đã lưu. Nhãn số 3 nghĩa là chữ số “3”, không phải một lượng đo liên tục.

CrossEntropyLoss lúc train dùng logits gốc và target long. API chỉ forward trong eval/inference_mode. Không thêm softmax vào cuối model rồi dùng lại CE như thể vẫn là logits.

## Áp dụng và giới hạn

Mạng này đủ nhỏ để đọc toàn bộ và thử trên CPU. Nó minh họa pipeline ảnh phân loại một nhãn; chưa có bounding box, segmentation mask hoặc nhiều đối tượng trong ảnh. CNN không tự cho biết vùng số ở đâu nếu dữ liệu chỉ dạy ảnh đã cắt một chữ số.

Mạng đơn giản có thể học tốt trong nguồn chữ số nhỏ, nhưng so baseline và đọc lỗi vẫn cần. Không suy rằng nhiều lớp hơn chắc chắn tốt hơn hoặc pretrained luôn cần thiết cho mọi bài.

## Tự làm

**05.04A.** Mạng trên có bao nhiêu logits cho batch 7?

**05.04B.** Softmax score lớn nhất 0.99 có bảo đảm ảnh ngoài miền là một chữ số đúng không?

[Lời giải theo mã 05.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc và đếm được toàn bộ CNN, tách logits/score/nhãn.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/03-padding-stride-and-pooling.md) · [Bài tiếp](../../05-images-and-cnn/lessons/05-augmentation-and-image-splits.md)
