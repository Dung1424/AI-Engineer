# Bài 08.05 — Các nhánh DL tiếp theo và đường sang LLM

## Đầu ra quyết định bài toán

Classification của chặng gán một nhãn cho ảnh. Detection cần vị trí hộp và nhãn cho đối tượng. Segmentation cần nhãn theo pixel; ví dụ ảnh 32×32 có thể cần 1,024 quyết định vị trí thay vì một nhãn chung. Không chỉ thay lớp cuối là hoàn thành mọi nhánh nếu dữ liệu/loss/metric khác.

RNN xử lý chuỗi với trạng thái đi qua các bước. LSTM và GRU dùng cơ chế cổng để điều tiết thông tin; chúng không bảo đảm tự nhớ mọi quan hệ dài hạn. CNN khai thác vùng cục bộ, còn attention học cách kết hợp các vị trí theo quan hệ dữ liệu. Những cơ chế này có thể cùng tồn tại trong các hệ thống khác nhau.

## Transformer và LLM nối từ nền nào

Transformer dùng các khối attention cùng các thành phần khác như feed-forward, normalization và biểu diễn vị trí. LLM thường học dự đoán token theo thiết kế/mục tiêu cụ thể. Tensor, logits, loss, gradient, train/eval và checkpoint mà bạn vừa học tiếp tục xuất hiện.

Chặng 5 đi sâu token/embedding/attention, sử dụng model, RAG và đánh giá ứng dụng. Không cần tự train một LLM từ đầu trên Mac để làm hệ thống dùng LLM tốt; chọn công việc phù hợp mục tiêu và tài nguyên.

## Học sâu theo nhu cầu

Bạn đã có nền thực hành PyTorch và một hệ thống ảnh nhỏ có kiểm chứng. Cần bổ sung dữ liệu/kiến trúc/loss/metric riêng khi sang detection, segmentation, âm thanh hoặc chuỗi thời gian. Mốc “đầy đủ” của chặng là quy trình nền và phạm vi project đã làm, không phải bao trọn mọi nghiên cứu DL.

Giữ thói quen hỏi: đầu vào/đầu ra là gì, tham số học ở đâu, đánh giá thế nào và khi phục vụ có giữ cùng giao ước không?

## Tự làm

**08.05A.** Segmentation cần nhãn dạng nào khác classification ảnh một nhãn?

**08.05B.** Những khái niệm nào của chặng này còn xuất hiện khi học LLM?

[Lời giải theo mã 08.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Xác định đúng ranh giới đã học và nền cần mang sang chặng 5.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/04-completion-project.md)
