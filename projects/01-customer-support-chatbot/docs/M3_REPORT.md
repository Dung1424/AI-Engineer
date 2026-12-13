# M3 — Cửa hàng tối giản và khu quản trị

Cập nhật nghiệm thu 12/12/2026. **M3 đã qua luồng kiểm trên trình duyệt: mua hàng mô phỏng, đăng nhập giữ giỏ, đơn khách/Admin, sửa sản phẩm và nháp/công bố chính sách.** Chưa bật intent vào chatbot; M4 và khu hỗ trợ staff M5 chưa hoàn tất.

## Hành vi đã có

| Khu vực | Nội dung |
| --- | --- |
| Khách | Cửa hàng, chi tiết sản phẩm, giỏ thay số lượng/xóa món, thông tin nhận hàng, COD/mô phỏng, danh sách/chi tiết đơn của mình và đường sang chat |
| Admin | Bố cục riêng; quản lý sản phẩm/giá/trạng thái bán; tìm khách, tạo/cập nhật đơn; soạn chính sách theo section, xem lịch sử và công bố |
| Staff | Giữ tài khoản và quyền riêng; màn hình nhận/trả lời ticket thuộc M5 |
| Checkout | Kiểm lại phiên và quyền trong transaction, tính giá từ DB, phát hiện giá đổi, lưu snapshot và chống đặt trùng kể cả request đồng thời |
| Chính sách | Revision bất biến, lưu nháp không đổi bản công bố, nguồn runtime từ PolicyService/database; topic mới tự xuất hiện trong tool definitions |

Giỏ giữ trong bộ nhớ qua các trang và khi khách vãng lai đăng nhập; logout/đổi người xóa giỏ, reload mất giỏ. Focus kiểm phiên không kéo admin đang nhập về account. Khi gửi checkout mà mất mạng, UI giữ payload/request_id và khóa sửa để thử lại cùng đơn. Tên/giá trong đơn giữ snapshot lúc mua, không thay khi admin sửa sản phẩm.

Phí giao hàng cố định 30.000đ, miễn từ 500.000đ. COD tạo đơn chưa thanh toán; demo chỉ có simulated, ghi rõ không thu tiền thật. Chưa có cổng thanh toán/webhook, hoàn tiền hoặc ghi nhận thu COD thực tế. Không mở rộng biến thể, khuyến mãi, kho hay tích hợp vận chuyển.

API ghi giữ Origin/CSRF của M2 và kiểm lại actor trong transaction. Staff không có quyền quản trị. Đơn ngoài customer trả 404. Admin sửa gửi revision; trạng thái đơn không đi ngược từ đã giao/hủy. Đơn checkout giữ nguyên chủ; đơn mẫu có thể gán chủ có chủ đích. Audit chỉ giữ người thao tác/hành động/mã tài nguyên/thời gian, không ghi địa chỉ hoặc mật khẩu.

## Migration local

Giữ nguyên 0001/0002, thêm 0003. Đã tạo snapshot bằng SQLite backup API, thử phục hồi, migrate bản sao và đối chiếu số dòng bảng cũ trước khi áp dụng lên file chính có backup riêng. Integrity/FK đạt; migration khớp ORM qua test.

| Dữ liệu cũ | Trước | Sau |
| --- | ---: | ---: |
| Hội thoại | 6 | 6 |
| Lượt chat | 11 | 11 |
| Tin nhắn | 22 | 22 |
| Đơn hàng | 2 | 2 |
| Ticket | 1 | 1 |
| Tài khoản | 3 | 3 |

Đã nạp 4 sản phẩm và 4 chính sách mẫu bằng seed-demo. Seed lặp không ghi đè dữ liệu có sẵn. Kiểm tự động dùng DB tạm. Riêng nghiệm thu giao diện 12/12 có tạo đơn mô phỏng MAY-1004 trong tài khoản user@may.vn, không thu tiền hoặc giao hàng. Biên bản m3-migration.json và backup nằm trong backend/runtime, không đưa vào Git/app học.

## Kiểm chứng

- Backend: 194 test đạt, 1 xfail nghiêm ngặt giữ cho lỗi câu model không nguồn thuộc M4.
- Frontend: 40 test đạt; TypeScript/Vite build đạt.
- Ruff kiểm code/migration/test và định dạng đạt.
- App học: 111 test đạt; bản đồ code, kế hoạch và nội dung repo 01 đã đồng bộ.
- Kiểm API: checkout → đơn khách/Admin → tool cùng database, giá/tổng/chủ đơn giả, rollback, cạnh tranh, vai trò, revision conflict, nháp/công bố, snapshot đơn và nguồn chat cũ.
- Kiểm component: giữ/xóa giỏ đúng tài khoản, bỏ refresh giỏ trả muộn, retry cùng request_id, xác nhận lại khi đổi giá, lưu sản phẩm và xác nhận công bố chính sách.

Ghi nhận giới hạn ở lần kiểm 11/12: các kiểm tự động chưa thay nghiệm thu LLM hoặc hành trình trình duyệt. Khi đó backend đang mở là bản cũ, không tự reload. Phiên thực thi bị chặn mở listener 8011/5175 (operation not permitted), nên không khởi động được server kiểm UI riêng. Đã mở /shop qua trình duyệt đang có: giao diện mới tải được nhưng API sản phẩm trả lỗi từ backend cũ. Chưa xác nhận thao tác mua hàng trên backend mới hoặc mọi kích thước màn hình.

## Chạy và nghiệm thu tiếp

Nhấn Ctrl+C trong Terminal đang chạy app rồi chạy:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot
python3 scripts/dev.py
```

Migration và dữ liệu mẫu local đã nạp. dev.py vẫn gọi init-db khi khởi động lại. Mở /shop, chọn sản phẩm, đặt COD/mô phỏng, xem đơn; đăng nhập admin để kiểm sản phẩm/đơn/chính sách. Dùng khách B xác nhận không đọc được đơn A. Thay trạng thái đơn rồi tra bằng bot; lưu nháp, công bố chính sách và kiểm nguồn cũ vẫn giữ nguyên.

Giới hạn: mã MAY-xxxx tối đa 9999, một process/SQLite, email chưa xác minh. Phí giao hàng cố định cần đồng bộ với chính sách khi đổi. Kiểm mọi câu AI và chặn finalize chính sách vừa đổi thuộc M4; hỗ trợ hai chiều với staff thuộc M5.


## Nghiệm thu giao diện ngày 12/12

Sau khi người dùng mở app, đã thao tác trực tiếp trên trình duyệt:

- Xem 4 sản phẩm, thêm sổ tay, chuyển checkout → login → trở lại checkout và giữ nguyên giỏ.
- Tạo MAY-1004 với thông tin nhận hàng có nhãn kiểm thử, giá 129.000đ + phí 30.000đ; trạng thái thanh toán mô phỏng, không thu tiền thật.
- Admin thấy cùng đơn, đổi sang đã xác nhận và cập nhật dự kiến giao; khách thấy thay đổi trong danh sách đơn.
- Sửa giá sổ 129.000đ → 130.000đ rồi khôi phục 129.000đ qua UI; đơn cũ vẫn giữ snapshot.
- Tạo policy warranty, tiêu đề Bảo hành (cửa hàng thực hành), nội dung bảo hành mẫu 12 tháng. Khi còn nháp, GET store không trả policy này; sau xác nhận công bố, store mới trả revision 1. Đây là dữ liệu giả lập kiểm thử, không là cam kết cửa hàng bên ngoài.
- Tài khoản customer không vào được admin/products; staff được đưa về account khi thử admin/orders.
- Chat có action tra MAY-1004 không gọi model; câu hỏi tự do ghép đơn và đổi trả đã được GLM thật trả lời đúng nguồn. Phát hiện một ca invalid_intent_plan ở M4 được ghi riêng, không gộp thành M3 đạt toàn bộ AI.

Đã xem bố cục chat ở màn rộng và màn hẹp, menu hội thoại hoạt động. Kết quả này không khẳng định đã kiểm mọi viewport hoặc tải lớn. M3 được chốt; M4 tiếp tục kiểm chất lượng phân loại và bộ smoke.
