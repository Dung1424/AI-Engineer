# Bài 07.02 — Các module và hai luồng train/inference

## Tách trách nhiệm để theo đường dữ liệu

config giữ hợp đồng/đường dẫn. data đọc nguồn và chỉ số split, Dataset/DataLoader cấp batch. preprocessing biến ảnh thành tensor dùng chung. models định nghĩa TinyCNN. engine chứa train_epoch/evaluate/fit_model, không cần biết HTTP hoặc vị trí file upload.

training điều phối thí nghiệm, baseline, chấm test và lưu. evaluation tính metric theo 10 lớp. reporting xuất lịch sử, lỗi và model card. artifacts lưu/nạp state_dict kèm metadata. service dùng model đã nạp để suy luận; api chỉ xử lý HTTP/lifespan/lỗi đầu vào. schemas mô tả response công khai.

## Luồng train có cập nhật

Nguồn digits→split IDs→Dataset→batch train→model/loss/backward/step. Mỗi epoch chấm validation, giữ state tốt nhất. Khôi phục checkpoint đã chọn, chấm test, viết report và lưu artifact. Chỉ luồng train có optimizer.step.

## Luồng inference giữ trạng thái đã học

File ảnh→kiểm tra/giải mã→cùng preprocessing→thêm batch→CNN eval/inference_mode→softmax→classes→response. Service nạp checkpoint một lần khi khởi động, không tạo mạng ngẫu nhiên mới cho mỗi ảnh và không train từ ảnh chưa nhãn.

Đây là cách tách hợp lý cho phạm vi bài học, không phải mọi hệ thống AI đều bắt buộc có chính xác các file này. Không tạo repository/database layer khi project chưa lưu dữ liệu nghiệp vụ vào database.

Mở project/README để xem đường dẫn từng file và tự chọn một request đi qua các module tương ứng.

## Tự làm

**07.02A.** optimizer.step thuộc luồng API hay train?

**07.02B.** Vì sao dùng cùng preprocessing module cho dataset và service?

[Lời giải theo mã 07.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Vẽ lại hai luồng và tìm được nơi xử lý mỗi trách nhiệm.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/01-task-and-data-contract.md) · [Bài tiếp](../../07-image-project/lessons/03-run-training.md)
