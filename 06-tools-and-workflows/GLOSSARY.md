# Thuật ngữ dùng trong chặng 6

| Từ | Hiểu bằng ví dụ báo cáo |
| --- | --- |
| Tool | Hàm/dịch vụ có tên, schema, điều kiện và lỗi; ví dụ `aggregate_sales` |
| Tool calling | Model đề xuất gọi tool; app kiểm và thực thi, gửi kết quả về |
| Schema | Hợp đồng cấu trúc/kiểu; không tự tạo quyền hay bảo đảm số đúng |
| Allowlist | Danh sách tool được phép ở bước hiện tại |
| Context | Dữ liệu/quyền app cấp cho tool, như snapshot đã chọn |
| Side effect | Thay đổi bên ngoài phép tính, như ghi record hoặc gửi email |
| Workflow | Luồng bước/nhánh được định nghĩa trong code |
| Agent | Vòng lặp có model chọn hành động tiếp theo dựa trên quan sát |
| State | Trạng thái nghiệp vụ hiện tại: status, version, snapshot, kết quả |
| Message history | Hội thoại phục vụ model; không thay thế state nghiệp vụ |
| Snapshot | Bản dữ liệu cố định của một run |
| Checkpoint | Tiến độ đã lưu để chạy tiếp; không tự đảo ngược email đã gửi |
| Retry | Thử lại một thao tác lỗi tạm thời trong giới hạn |
| Resume | Tiếp tục run bị chặn sau khi xử lý nguyên nhân |
| Idempotency key | Khóa nhận diện một yêu cầu logic để gửi lặp không tạo run mới |
| Fingerprint | Hash của nội dung request cần so sánh khi dùng lại key |
| Transaction | Nhóm thay đổi trong một database cùng commit hoặc cùng rollback |
| Optimistic version | Caller gửi version đã đọc; server chặn nếu state đã thay đổi |
| Outbox | Ghi ý định gửi cùng transaction; worker gửi ngoài và chống trùng riêng |
| Budget | Giới hạn lượt/calls/bước/thời gian/chi phí; hết giới hạn phải dừng |
| Trace | Chuỗi sự kiện để hiểu đường chạy và lỗi |
| Golden fixture | Dữ liệu nhỏ với đáp án biết trước, như 91.45 USD |
| Reconciliation | Đối chiếu bất biến, như tổng nhóm bằng tổng chung |
| MCP | Giao thức tích hợp dữ liệu/công cụ; không tự là planner hoặc cơ chế quyền đầy đủ |

[Mục lục](README.md)
