# Bài 01.04 — Tool đọc, tạo nháp và có tác dụng ghi

## Không phải mọi call đều có cùng hậu quả

Đọc dữ liệu hoặc tính tổng thường có thể chạy lại mà không đổi dữ liệu nghiệp vụ. Tạo nháp trong bộ nhớ cũng khác công bố một bản ghi. Gửi email, trừ tiền hoặc ghi hệ bên ngoài có tác dụng cần hợp đồng chống lặp và quyền riêng.

Project chỉ cho executor chạy effect read/draft. Publication là bản ghi SQLite cục bộ qua engine/repository, gated bởi review; không được expose cho agent demo. Không có gửi email, chuyển tiền hoặc hành động đối ngoại.

## Độ tin cậy không đến từ tên tool

Tool có thể đọc nhãn sai, trả dữ liệu lỗi hoặc gặp timeout. Cần schema đầu ra và kiểm tra đối chiếu. Với tổng theo nhóm, phải cộng các nhóm khớp tổng chung và giữ đúng currency/đơn vị.

Một lời mô tả “an toàn” không biến tool ghi thành có thể retry tùy ý. Ranh giới effect phải được thiết kế ở code và storage/provider, không chỉ trong prompt.

## Áp dụng

Gắn loại effect, đầu ra và chính sách retry khi viết registry. Khi thêm tool mới, nêu nó đọc/ghi gì và điều kiện nào phải đúng trước/sau, để người đọc hiểu phạm vi quyền.

## Tự làm

**01.04A.** Tool gửi email có thể retry giống phép cộng thuần mà không nghĩ thêm không?

**01.04B.** Agent demo của chặng có quyền publish báo cáo không?

[Lời giải theo mã 01.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân loại effect và thiết kế ranh giới quyền trước khi chạy.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/03-workflow-versus-agent.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/01-input-schemas.md)
