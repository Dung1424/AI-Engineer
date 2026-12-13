# M5 — Nhân viên tiếp quản và hỗ trợ hai chiều

Ngày kiểm: 12/12/2026, giờ Việt Nam. Đã hoàn tất chức năng M5 trong phạm vi một cửa hàng local, một API process và SQLite. Bộ phát triển model 24/24 của M4 vẫn là bằng chứng riêng; M5 bổ sung kiểm hỗ trợ tất định và hành trình trình duyệt hai tài khoản. Chưa thay tập nghiệm thu độc lập của M6.

## Chức năng đã có

| Phần | Hành vi |
| --- | --- |
| Khách yêu cầu hỗ trợ | Tạo ticket waiting, đổi conversation sang waiting_staff, ghi thông báo; vẫn nhắn thêm được, không gọi model |
| Nhân viên | `/staff` tự mở sau đăng nhập; tab Chờ tiếp nhận, Tôi phụ trách, Đã kết thúc cùng số lượng và phân trang cursor |
| Tiếp nhận | Claim có revision; chỉ một người nhận thành công khi cạnh tranh; chuyển staff_active và báo cho khách |
| Trả lời | Tin staff có author/client_message_id, nhãn nhân viên và sequence; chỉ người nhận hoặc Admin được ghi |
| Bàn giao | Chuyển về chatbot đóng ticket và bật bot; kết thúc hỗ trợ đóng ticket và khóa ô gửi của khách |
| Lịch sử | Lần hỗ trợ mới tạo ticket mới; ticket cũ chỉ đọc, không bị ghi đè; reload/đăng nhập lại giữ dữ liệu đã commit |
| Đồng bộ | Poll inbox/events mỗi 3 giây; cursor, has_more và turn_updates; bỏ response đến muộn khi đổi/đóng ticket |
| Thử lại | Giữ nội dung, request_id và revision khi mất kết nối; replay không tạo hai tin hoặc mở lại ticket đã đóng |
| Bot đang chạy | Handoff hủy turn và tăng bot_epoch; kết quả cũ không xuất hiện kể cả đã chuyển lại bot |

`SupportService`/`TicketRepository` xử lý các lệnh với xác thực lại phiên, quyền và transaction. Migration 0005 thêm lịch sử ticket, CHECK/partial unique index, sequence, author và bảng support_operations. `init-db` tạo backup đã kiểm phục hồi trước khi nâng cấp database hiện có.

## Kiểm hỗ trợ tất định

Lệnh từ `backend`:

```bash
.venv/bin/python -m pytest -q tests/test_staff_support.py tests/test_staff_migration.py
```

**24/24 ca đạt**: 23 ca hỗ trợ có tham số hóa và một ca migration. Nhóm này dùng model mô phỏng hoặc không gọi model; không dùng để chấm chất lượng GLM.

| Nhóm kiểm | Kết quả |
| --- | --- |
| Khách → waiting → claim → nhắn → trả bot → hỗ trợ mới → resolved → resume | Đạt qua API/database |
| Hai staff claim đồng thời | Một 200, một 409 |
| Ghi bởi staff khác, khách gọi staff, staff gọi admin/customer | Từ chối đúng quyền |
| Chưa claim mà trả lời/kết thúc, revision cũ, phiên staff bị thu hồi | Từ chối |
| Replay claim/message/resolve và handoff sau ticket đóng | Trả kết quả gốc; không ghi trùng/mở lại |
| Retry tin khách sau resume, request_id khác nội dung | Không gọi bot cho tin hỗ trợ cũ; từ chối nội dung khác |
| Handoff khi bot chạy; quay lại bot trước khi kết quả cũ về | Turn cancelled, không có assistant muộn |
| Events phân trang, không mất/trùng tin; inbox counts/cursor | Đạt |
| Ghi SQL sai author/role, ticket active trùng, assigned thiếu assignee, trạng thái cũ | Constraint từ chối |
| Nâng M4 có tin customer/legacy, turn, feedback và ticket | Giữ nội dung/quyền/feedback; sequence đúng; foreign_key_check sạch; init-db lặp không seed |

Frontend có kiểm thử response chọn ticket/poll đến muộn, đóng hội thoại đang tải, replay cũ không làm lùi ticket, retry giữ payload/key, chặn gửi đôi, lỗi kết nối và phục hồi. Kiểm component bấm nhận → trả lời → chuyển bot, mở/đóng nguồn; kiểm giữ bản nháp khi backend từ chối trước lúc lưu tin và tin cancelled vẫn còn lịch sử.

Kết quả kiểm cuối: toàn bộ backend **249/249**, frontend **63/63** (14 file); `npm run build` kiểm TypeScript và tạo bundle đạt. Ruff check/format, pip check, Prettier cho các file frontend vừa sửa và `git diff --check` đạt. Dữ liệu runtime/model và bí mật không được đưa vào các file tài liệu hoặc code mới.

## Hành trình trên giao diện và database đang chạy

Khách đăng nhập ở `127.0.0.1:5174`, nhân viên ở `localhost:5174` để cookie tách biệt; cả hai dùng chung backend và database. Hội thoại thử có tên **Kiểm thử M5 — 12/12/2026**; không gửi tin tới hệ thống bên ngoài.

| Thao tác đã thực hiện | Quan sát |
| --- | --- |
| Khách handoff và gửi mô tả trong lúc chờ | Có system event và tin khách; bot không chen vào |
| Staff đăng nhập, đọc ticket, claim | Tự vào `/staff`; chờ giảm về 0, phụ trách tăng lên 1; khách thấy nhân viên đang hỗ trợ |
| Staff trả lời bằng Enter | Khách thấy đúng nội dung và nhãn nhân viên |
| Khách nhắn mã đơn | Nhân viên nhận được qua polling |
| Reload cả hai phiên | Giữ trạng thái, lịch sử và ticket phụ trách; staff mở lại từ tab Tôi phụ trách |
| Staff chuyển bot; khách gửi “Xin chào Mây” | Có system event bàn giao và assistant thật trả lời |
| Khách yêu cầu hỗ trợ lần hai | Ticket mới, ticket cũ được giữ và chỉ đọc |
| Staff nhận rồi kết thúc lần hai | Khách thấy đã kết thúc; không có ô gửi, có nút quay lại bot/yêu cầu mới |
| Khách quay lại bot | Hội thoại active, ô gửi xuất hiện |
| Staff và khách đăng xuất/đăng nhập lại | Ticket và lịch sử còn nguyên, đúng vai trò |

Đối chiếu DB chỉ cho hội thoại thử: migration **0005**, **12 tin** theo sequence liên tục (7 system, 3 user, 1 staff, 1 assistant), **hai ticket resolved**, **một turn completed**. Turn sau bàn giao dùng **@cf/zai-org/glm-4.7-flash**, **support.intent.4**, **support.bounded.1**, một model round, duration_ms **1164,696**. Không lấy một mẫu này để suy ra p95 hoặc độ chính xác model. Bằng chứng local ở `backend/runtime/m5-browser-verification.json`, được bỏ qua bởi Git như dữ liệu runtime khác.

## Lỗi tìm thấy và đã sửa khi kiểm

- Bảng StoreContext bị dựng ở desktop dù chưa mở, chiếm vùng hội thoại và che khu trả lời. Khu staff chỉ dựng bảng khi xem nguồn, hiển thị nổi và có nút đóng. Đã kiểm lại bố cục bằng ảnh chụp và thực hiện được gửi/bàn giao.
- Đóng ticket trên màn hình nhỏ chưa hủy response đang tải. Thao tác clearSelection tăng version và xóa trạng thái tải; có kiểm response muộn.
- Replay trả snapshot ticket cũ có thể làm lùi trạng thái đã đóng trên UI. Chỉ nhận kết quả có revision không nhỏ hơn dữ liệu đang hiển thị.
- Tin bị từ chối trước lúc lưu có thể làm mất bản nháp. Giao diện giữ nội dung nếu chưa có tin server; nội dung của hội thoại cũ không được đưa vào ô nhập hội thoại mới.

## Giới hạn và bước tiếp

Bản nháp và request chưa rõ kết quả chỉ giữ trong bộ nhớ trang; reload mất dữ liệu chưa gửi, không mất lịch sử đã commit. Polling có độ trễ tới chu kỳ cập nhật; chưa có WebSocket, đính kèm, phân công lại hoặc thông báo ngoài ứng dụng. Mọi staff được đọc hộp thư hỗ trợ của cửa hàng; quyền ghi giới hạn người nhận/Admin. Cần thiết kế lại phạm vi đọc nếu mở nhiều cửa hàng/nhóm.

Handoff chặn việc lưu kết quả bot muộn, không bảo đảm nhà cung cấp dừng inference hoặc tính phí. Kiểm cạnh tranh/mất mạng dựa trên test tất định; lượt model thật chỉ kiểm bot hoạt động lại sau bàn giao. Hành trình cửa hàng/admin, quyền đơn/chính sách và 24 câu phát triển model đã được ghi riêng ở M3/M4; phiên M5 không chạy lại một vòng liên tục toàn bộ hành trình cửa hàng. Tiếp theo là M6 với tập nghiệm thu giữ riêng và M7 hoàn thiện bàn giao/app học.

## Cập nhật sau dùng thử và đồng bộ app học

Đã sửa tự cuộn ở cả khu khách và nhân viên: polling không có tin mới không cuộn; khi đang đọc phía trên, nhận tin hoặc đổi trạng thái bot vẫn giữ vị trí. Chỉ theo tin mới khi gần cuối; đổi hội thoại mở cuối lịch sử mới. Logic dùng chung tại `frontend/src/composables/useChatScroll.ts`, có bảy ca kiểm vị trí và trạng thái.

Đã tách hiệu ứng chờ bot khỏi việc gửi tin cho nhân viên. `ChatView.vue` chỉ dựng typing-indicator khi hội thoại active; nút gửi vẫn báo đang gửi HTTP. Kiểm backend xác nhận customer_message ở waiting_staff và staff_active không gọi provider; kiểm thêm replay sau resume và chặn bot cũ đến muộn. Lần kiểm sau sửa: frontend **73/73** và build đạt; ba ca backend tập trung vào không gọi bot/replay/handoff đạt. Đây là kết quả sau mốc 249/63 phía trên, không tuyên bố đã chạy lại toàn bộ backend ở lần sửa giao diện.

App học đã đồng bộ repo 01 đến M5: mục đích ba vai trò; bốn luồng bot, cửa hàng/quản trị, nhân viên và đồng bộ; sơ đồ tương ứng; bản đồ route/service/repository/migration/frontend; bài thực hành và xử lý lỗi. Trạng thái/báo cáo M5 dùng định dạng nguồn để tab kế hoạch nhận đúng completed và mở được M5_REPORT.md. M6/M7 chưa hoàn tất; việc đồng bộ app học không thay nghiệm thu độc lập hoặc bàn giao toàn bộ.
