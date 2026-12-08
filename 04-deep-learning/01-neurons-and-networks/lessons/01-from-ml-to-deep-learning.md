# Bài 01.01 — Từ Machine Learning sang Deep Learning

## Điều gì được giữ lại từ chặng trước

Bạn đã học cặp đầu vào/nhãn, train/validation/test và metric. Deep Learning vẫn là một nhánh của Machine Learning: model có tham số, học bằng dữ liệu và cần kiểm chứng trên trường hợp chưa dùng để lựa chọn. Một mạng nơ ron không được miễn các lỗi leakage hoặc overfit.

Ở ML bảng, bạn có thể tự chọn độ dài tin nhắn, số lần liên hệ. Với ảnh, đầu vào ban đầu là các giá trị pixel. Nhiều lớp của mạng biến chúng thành biểu diễn trung gian rồi thành điểm số cho từng nhãn. Các phép biến đổi này có tham số được học cùng mục tiêu cuối, thay vì mỗi đặc trưng đều do người viết code định nghĩa tay.

## Ví dụ nối với công thức đã biết

`prediction = w*x + b` là một phép biến đổi tuyến tính đơn giản. Một neuron thêm activation vào đầu ra đó. Một mạng ghép nhiều phép biến đổi; nhiều lớp tuyến tính nhưng không có activation phi tuyến vẫn có thể gộp thành một phép tuyến tính tương đương.

“Deep” nói tới nhiều lớp biến đổi, không phải nhãn bảo đảm chất lượng. Với 100 hàng dữ liệu bảng, model đơn giản có thể hợp lý hơn một mạng lớn. Với ảnh có cấu trúc không gian, CNN là một cách đưa giả định về vùng lân cận và chia sẻ tham số vào model.

## Chặng này dùng để làm gì

Bạn sẽ tự tính một neuron và một bước cập nhật, đọc tensor theo shape, viết training loop rồi xây CNN nhận ảnh chữ số. Cuối cùng, lưu chính checkpoint được chọn bằng validation và đưa vào API. Model pretrained ở phần 06 là một luồng riêng, được gọi đúng là transfer learning khi thật sự dùng trọng số đã học.

Chưa cần biết Transformer để bắt đầu. Nếu còn lẫn vai trò train/test hoặc gradient, ôn đúng phần liên quan ở chặng 3 và chặng toán rồi quay lại.

## Tự làm

**01.01A.** Deep Learning có bỏ qua bước chia train/test được không?

**01.01B.** Ghép hai lớp tuyến tính liên tiếp không có activation có tự tạo quan hệ phi tuyến không?

[Lời giải theo mã 01.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích được DL thuộc ML, học biểu diễn và vẫn cần quy trình đánh giá.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/02-one-neuron.md)
