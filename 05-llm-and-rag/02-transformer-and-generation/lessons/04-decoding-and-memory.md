# Bài 02.04 — Sinh token, sampling và bộ nhớ

## Sinh từng bước

Model tạo logits, chọn token rồi nối vào chuỗi để dự đoán tiếp. Greedy chọn logit lớn nhất mỗi bước, không bảo đảm thông tin đúng hoặc câu toàn chuỗi tốt nhất. Với T>0, temperature chia logits trước softmax: [2,1,0] ở T=2 thành [1,0.5,0]. T=0 thường là chế độ riêng của provider, không tính bằng chia 0.

Top-p tích lũy ứng viên theo xác suất. Với [0.5,0.3,0.2], p=0.7 thường giữ hai ứng viên đầu vì 0.5 chưa đủ, 0.8 mới vượt. Các quy tắc lấy mẫu điều khiển đa dạng, không xác minh sự thật.

## Tài nguyên cũng có nhiều phần

Một tỷ weights ở 2 byte cần khoảng 2 GB hệ thập phân cho weights; 4-bit lý tưởng 0.5 GB. Còn overhead, activations và KV cache. Training thêm gradients/optimizer nên khác xa inference.

KV cache hỗ trợ tránh tính lại key/value trong thiết kế sinh autoregressive, không tự học cuộc chat vào weights. Quantization có thể đổi chất lượng/tốc độ tùy runtime/phần cứng.

## Trên máy cá nhân

Bắt đầu lab CPU nhỏ. Project không tự tải model lớn hoặc tự cài Ollama. Model thật cần chọn theo RAM, tiếng Việt, license và kết quả đo. Không gọi một model “tốt nhất” chỉ từ tên/tag.

## Tự làm

**02.04A.** T=2 biến logits [2,1,0] thế nào?

**02.04B.** Hai GB weights có phải tổng RAM bảo đảm của model không?

[Lời giải theo mã 02.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tách sampling khỏi factuality, ước lượng tài nguyên có giả định.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/03-next-token-training.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/01-provider-and-http-contract.md)
