# Tiến độ tool và workflow

Chỉ đánh dấu khi tự làm và giải thích được; chạy đáp án không thay bài của bạn.

- [ ] 01.01 Từ hàm Python tới một tool có hợp đồng: Mô tả được tool bằng input, output, điều kiện và lỗi.

- [ ] 01.02 Tool calling: model đề xuất, ứng dụng thực thi: Theo được propose→validate→execute→result→model, không nhầm quyền.

- [ ] 01.03 Workflow cố định và agent chọn bước tiếp: Chọn workflow/agent từ nhu cầu điều phối, không từ tên công nghệ.

- [ ] 01.04 Tool đọc, tạo nháp và có tác dụng ghi: Phân loại effect và thiết kế ranh giới quyền trước khi chạy.

- [ ] 02.01 Schema đầu vào: kiểm kiểu và miền giá trị: Viết schema có giới hạn và phân biệt cấu trúc với nghiệp vụ.

- [ ] 02.02 Tool result và số liệu có thể đối chiếu: Giữ số liệu/đơn vị có kiểm chứng và phân biệt schema với tính đúng công thức.

- [ ] 02.03 Registry, allowlist và context do server cấp: Chặn đúng tool/tên/arguments trước handler và giữ ranh giới context.

- [ ] 02.04 Dữ liệu trong CSV không là quyền ra lệnh: Giữ dữ liệu/model text tách khỏi chỉ dẫn và quyền hành động.

- [ ] 03.01 Vẽ workflow bằng trạng thái và cạnh: Vẽ được trạng thái, cạnh và điều kiện chuyển của project.

- [ ] 03.02 State nghiệp vụ khác lịch sử chat: Thiết kế state có cấu trúc, tách khỏi tài nguyên và messages.

- [ ] 03.03 Snapshot đầu vào và checkpoint giữa bước: Truy đúng đầu vào và ranh giới checkpoint/re-execution.

- [ ] 03.04 Duyệt đúng nội dung, không chỉ một ID tác vụ: Gắn quyết định review với đúng draft/version và nêu giới hạn lab.

- [ ] 04.01 Lỗi nào sửa dữ liệu, lỗi nào thử lại: Phân loại lỗi và gắn đúng quyết định dừng/chặn/thử lại.

- [ ] 04.02 Retry có giới hạn và chỉ ở ranh giới an toàn: Đếm đúng attempts và đặt retry ở ranh giới effect phù hợp.

- [ ] 04.03 Deadline, timeout và cancel không phải phép xóa thời gian: Nêu đúng bảo đảm của timeout/cancel và không retry mù khi outcome chưa rõ.

- [ ] 04.04 Resume, terminal state và điều kiện dừng: Theo được phục hồi có giới hạn và phân biệt stop với thành công nghiệp vụ.

- [ ] 05.01 Idempotency key: gửi lại không tạo tác vụ mới: Gắn key ổn định với fingerprint và kiểm được no-duplicate task.

- [ ] 05.02 Ledger và transaction của publication cục bộ: Nêu đúng ranh giới atomic và không mở rộng nó sang hệ ngoài.

- [ ] 05.03 Effect ngoài và khoảng trống khi crash: Nhận ra crash gap và đặt idempotency ở đúng effect boundary.

- [ ] 05.04 Hai request cùng version: xử lý cạnh tranh: Theo được concurrency và phân biệt revision với version graph.

- [ ] 06.01 Một agent loop có thể đọc hết: Theo được loop và tách proposal/model text khỏi facts.

- [ ] 06.02 Budget và xác minh mục tiêu cuối: Chặn loop bằng budget và xác minh kết quả từ dữ liệu thực thi.

- [ ] 06.03 Kết nối planner thật: Kết nối đúng giao thức và giữ quyền/budget độc lập model.

- [ ] 06.04 Đặt framework và MCP vào đúng vai trò: Chọn đúng tầng công cụ và giữ trách nhiệm ứng dụng.

- [ ] 07.01 Trace cho biết điều gì thật sự đã chạy: Đọc trace theo ID, trạng thái và phạm vi commit.

- [ ] 07.02 Golden fixture và đối chiếu số: Dùng fixture/invariant và đối chiếu độc lập phù hợp.

- [ ] 07.03 Chủ động gây lỗi để kiểm phục hồi: Thiết kế fault scenario và nêu đúng giới hạn kiểm chứng.

- [ ] 07.04 Đánh giá agent theo nhiệm vụ và chi phí: Đánh giá facts, quyền, budget và phân biệt các mức thử nghiệm.

- [ ] 08.01 Hợp đồng và các lớp project: Theo được trách nhiệm từng lớp và phạm vi dữ liệu/effect.

- [ ] 08.02 CLI: đọc bản nháp rồi review: Chạy và giải thích được điểm review và publication local.

- [ ] 08.03 API, state và phục hồi: Dùng endpoint/version đúng và nêu giới hạn phục vụ.

- [ ] 08.04 Hoàn thành chặng và nối triển khai: Tự vận hành/giải thích được core và nền sang chặng7.
