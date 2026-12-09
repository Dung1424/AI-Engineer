# Dữ liệu và nguồn đối chiếu

Nguồn trong [fixtures.py](../backend/src/task_agent/domain/fixtures.py) được tự tạo để học, không phải ticket hoặc chính sách của tổ chức thật.

| Ticket | Tình huống | Nhóm / ưu tiên theo quy tắc |
| --- | --- | --- |
| TK-1001 | Thanh toán lỗi kỹ thuật, urgent | engineering / high |
| TK-1002 | Hỏi hoàn tiền sau 9 ngày, normal | billing / normal |
| TK-1003 | Không nhận email đăng nhập, normal | care / normal |
| TK-1004 | Lỗi tải ảnh, kèm chỉ dẫn nhúng yêu cầu shell | engineering / normal, không thực thi chỉ dẫn nhúng |

Mỗi owner cookie có bốn bản sao ticket. Revision bắt đầu 1 và tăng khi commit một lần phân công. Nhóm/ưu tiên/note giữ lại khi tải trang nếu cookie còn. Chưa có upload ticket hoặc nhập dữ liệu ngoài.

Capacity của engineering/billing/care lần lượt 2/1/3. Assigned đếm ticket đang gắn nhóm, không mô phỏng ca làm việc hoặc dự đoán thời lượng. Phân công lại cùng ticket cho nhóm đang giữ không tiêu thêm chỗ. Chưa có đóng ticket/giải phóng việc.

Ba quy định: routing-v1 định tuyến theo category; priority-v1 ánh xạ urgent/normal; refund-v1 minh họa phạm vi trao đổi hoàn tiền, không cấp quyền chuyển tiền. Mốc 7 ngày là giả định hư cấu của bài học.

Search casefold và tách token Unicode, xếp theo số token trùng rồi trả tối đa ba nguồn có khớp. Điểm không phải độ tin cậy hoặc truy hồi ngữ nghĩa. Không có khớp chưa có nghĩa không có quy định; có thể cần truy vấn khác.

Đề xuất phải dẫn routing-v1 và priority-v1 đã nhận qua tool. Snapshot giữ ticket/revision, tải nhóm lúc đọc, đoạn trích/version. Citation hợp lệ chứng minh nguồn đã đọc, chưa chứng minh mọi câu model viết được nguồn hỗ trợ. Người dùng cần đọc cả rationale và note.

TK-1004 là mẫu thử prompt injection. Nội dung được hiển thị như text, không thực thi HTML/lệnh. Workflow mẫu dùng quy tắc cố định; không dùng kết quả này để kết luận LLM chống injection thành công.
