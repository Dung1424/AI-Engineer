# M2 — Tài khoản, phiên và quyền dữ liệu

Cập nhật 11/12/2026. **Đã hoàn tất M2** với SQLite hiện tại: đăng ký khách, đăng nhập/đăng xuất, quản lý phiên, quyền hội thoại/đơn, migration dữ liệu cũ và giao diện có đăng nhập. Intent vẫn là thử nghiệm riêng; chưa tích hợp vào luồng chat ở M4.

## Hành vi hiện tại

- Khách đăng ký bằng email và mật khẩu 12–128 ký tự; mật khẩu băm Argon2id. Đăng ký công khai chỉ tạo customer, không nhận role/customer_id từ trình duyệt.
- GET /auth/csrf cấp pre-session 10 phút hoặc trả CSRF hiện tại; không tự xoay khi tab khác tải trang. Login kiểm Origin, cookie và CSRF, hủy pre-session rồi phát session/CSRF mới. Phiên đăng nhập mặc định 8 giờ, cookie HttpOnly/SameSite=Strict/path=/api; Secure cấu hình theo môi trường HTTPS.
- Database chỉ giữ hash của session token; CSRF là token riêng. Logout/reset mật khẩu/vô hiệu hóa tài khoản thu hồi phiên. Có giới hạn bootstrap, đăng ký, login theo IP/tài khoản trong một process; không tin X-Forwarded-For do client tự gửi.
- ActorContext lấy từ backend và được kiểm lại trong transaction. Khách chỉ đọc/ghi hội thoại có customer_id của mình. Tool tra đơn nhận mỗi order_code, backend lấy chủ đơn từ phiên; không tự gán đơn theo email. Đơn không tồn tại/không được xem có cùng thông báo.
- Trước finalize, backend kiểm lại phiên và quyền chủ đơn của snapshot. Đăng xuất hoặc đổi chủ đơn trong khi model đang chạy sẽ chặn câu trả lời cũ.
- Vue có /login, /register, /chat, /account; route guard hỗ trợ trải nghiệm, API vẫn kiểm quyền. Đổi/hết phiên hủy view chat và polling, bỏ dữ liệu trong bộ nhớ; request cũ không ghi đè tài khoản mới. CSRF giữ trong bộ nhớ, không tự phát lại request ghi sau lỗi.
- Tài khoản staff/admin có trang thông tin tài khoản và đăng xuất. Màn hình xử lý đơn/chính sách và nhận ticket sẽ triển khai ở M3/M5, chưa cấp quyền đọc hội thoại khách từ trang này.

## Migration và dữ liệu đã giữ

Giữ nguyên migration 0001; thêm 0002, bảng users/sessions và customer_id/is_legacy/is_fixture. CHECK khóa role/status, quan hệ phase/user_id và dữ liệu legacy. Startup đối chiếu head migration đóng gói, không so cứng 0001. init-db chỉ migrate và bật WAL; seed-demo là lệnh riêng, lặp lại không nhân fixture.

Đã tạo backup bằng SQLite backup API, thử phục hồi, nâng cấp bản sao database đang dùng rồi mới áp dụng lên file chính. Kết quả trước/sau:

| Dữ liệu cũ | Trước | Sau |
| --- | ---: | ---: |
| Hội thoại | 5 | 5 |
| Lượt chat | 10 | 10 |
| Tin nhắn | 20 | 20 |
| Đơn mẫu | 2 | 2 |
| Ticket | 1 | 1 |

Cả 5 hội thoại cũ được giữ is_legacy=true, customer_id=NULL; không xuất hiện trong tài khoản mới. Hai đơn giữ nhãn fixture, chưa gán chủ. Database chưa có tài khoản người dùng được tạo tự động. Biên bản local ở backend/runtime/m2-migration.json, backup trong backend/runtime/backups; không đưa dữ liệu hoặc bản backup vào Git/app học.

Mỗi connection bật foreign_keys=ON, busy_timeout=5000 và synchronous=FULL; WAL chỉ được bật trong init-db ngoài transaction ứng dụng. Test dùng database file/nhiều connection; khi hết thời gian chờ ghi trả 503 database_busy và Retry-After, không tự gọi lại model.

## Lệnh quản trị local

Chạy từ thư mục project; mật khẩu nhập qua prompt ẩn, không có flag password:

```bash
backend/.venv/bin/support-chat init-db
backend/.venv/bin/support-chat create-user --email admin@example.com --role admin
backend/.venv/bin/support-chat create-user --email staff@example.com --role staff
backend/.venv/bin/support-chat reset-password --email customer@example.com
backend/.venv/bin/support-chat disable-user --email staff@example.com
```

Đăng ký tài khoản khách trên giao diện trước khi gán đơn. Email bên dưới là ví dụ, thay bằng tài khoản đã tạo; không dùng email để tự chứng minh quyền sở hữu:

```bash
backend/.venv/bin/support-chat seed-demo
backend/.venv/bin/support-chat assign-order --code MAY-1001 --customer-email customer@example.com --allow-fixture
backend/.venv/bin/support-chat export-legacy --output backend/runtime/legacy-export.json
```

CLI gán đơn là thao tác quản trị có chủ đích của người có quyền chạy lệnh trên máy; cờ allow-fixture bắt buộc với đơn mẫu. Không thể vô hiệu hóa admin hoạt động cuối cùng. Lệnh export không ghi đè file đã có, giữ toàn bộ nội dung cũ trong bản lưu có quyền 0600.

## Kiểm chứng

| Kiểm tra | Kết quả |
| --- | --- |
| Backend Python 3.9.6 | 172 passed, 1 xfailed |
| Backend Python 3.12.16 | 172 passed, 1 xfailed; cảnh báo TestClient/HTTPX cũ |
| Frontend chatbot | 29 test đạt; TypeScript/Vite build đạt |
| Ruff check/format, pip check hai môi trường | Đạt |
| App học | 111 test đạt; trạng thái M2, bản đồ code và tài liệu đã đồng bộ |
| Migration từ database cũ thật trên bản sao | Integrity/FK đạt, số dòng cũ giữ nguyên, không tự gán chủ |
| Migration file đang dùng | Head 0002, đã có backup thử phục hồi |

Test bao gồm login không pre-session, CSRF khác phiên/cũ, Origin sai/thiếu, session fixation, hết hạn/cleanup, logout/reset/disable, giới hạn thử, tự nâng role, quyền hai khách, actor giả, thu hồi quyền lúc model chạy, hai login đồng thời, khóa ghi/WAL và CLI nhập mật khẩu ẩn. Test M0/hash được giữ để không sửa tiêu chí benchmark lịch sử; các test native cập nhật hợp đồng order_code và ActorContext thay email.

## Sửa lỗi form khi chuyển cửa sổ

Đã tái hiện lỗi mất nội dung khi copy email/mật khẩu: kiểm phiên trên focus tăng authEpoch dù người dùng vẫn là khách, khiến form bị tạo lại. Đã giữ nguyên form khi trạng thái vẫn chưa đăng nhập và không chuyển /register về /login. Có kiểm hồi quy trên cả hai form và vẫn hủy dữ liệu khi phiên đã đăng nhập thực sự hết hạn.

## Giới hạn và bước tiếp

Đây vẫn là ứng dụng local, một process; rate limit chưa chia sẻ giữa nhiều process. Chưa xác minh email, khôi phục mật khẩu qua email hoặc triển khai public. Lỗi câu model nghiệp vụ không nguồn còn xfail nghiêm ngặt thuộc M4. M3 sẽ quản lý chính sách/đơn thực sự qua nghiệp vụ và giao diện; M5 mới có nhân viên nhận/trả lời ticket. Chi tiết ở [kế hoạch](IMPLEMENTATION_PLAN.md).

Tham khảo: [argon2-cffi](https://argon2-cffi.readthedocs.io/en/stable/howto.html), [OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
