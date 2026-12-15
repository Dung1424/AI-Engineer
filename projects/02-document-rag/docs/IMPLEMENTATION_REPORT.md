# Báo cáo triển khai Mây Knowledge
Ngày 14/12/2026. Repo 1 giữ nguyên; thay đổi nằm ở repo 2 và nội dung liên quan trên app học.

## Hành vi đã triển khai
- Tài khoản thật với kho riêng tồn tại qua các lần đăng nhập. Argon2id, session hash, cookie HttpOnly/SameSite, CSRF và hạn chế thử đăng nhập trong process.
- Nhập TXT/Markdown/PDF có chữ, chia đoạn giữ trang/vị trí, chống trùng nội dung và quota.
- Embedding BGE-M3 và trả lời Qwen 3.8 27B qua Cloudflare thật. Không nạp mẫu/chọn provider/chọn chế độ trích đoạn trong UI.
- Model trả từng ý cùng bằng chứng; backend kiểm schema, ID và quote nguyên văn. Thiếu nguồn thì từ chối; lỗi model được báo để retry.
- Revision, index snapshot, request_id, lease, attempt token và session guard trước finalize.
- Tạo phiên bản tài liệu mới; nguồn cũ bất biến để mở từ lịch sử. Xóa file xóa cả family và câu hỏi có nguồn liên quan.
- UI tông xanh rừng, màn xác thực, workspace desktop/mobile, quản lý file, đọc nguồn và lịch sử.
- App học có mục đích dễ hiểu, một luồng liên tục giải thích thuật ngữ, kiến trúc tổng thể/thư mục/lớp, kế hoạch theo nguồn Markdown và lệnh chạy/dừng có copy.

## Xác minh
| Kiểm tra | Kết quả |
| --- | --- |
| Backend | 71 test qua |
| Frontend | 20 test qua |
| App học | 113 test qua sau khi đồng bộ nội dung |
| Build frontend | Qua |
| Build app học | Qua |
| API và hai giao diện local | Đã nhận HTTP 200 |
| Model thật, prompt v2 (lịch sử, GLM) | Dev 5/5; regression 10/10; không có API lỗi trong lần này |

Báo cáo chi tiết và cả lần timeout/mismatch trước đó: [EVALUATION.md](EVALUATION.md). Bộ 15 câu đã biết không phải holdout độc lập. M6 chưa hoàn tất.

## Cải tiến tài liệu dài

Prompt v5 với Qwen đã hoàn tất 22/22 ca hồi quy tổng hợp trên 79 đoạn nguồn cũ, không có lỗi API trong lượt này. Trung vị 10,03 giây, P95 30,72 giây; tốc độ còn biến động. Chi tiết thay đổi, kết quả trước có lỗi và giới hạn phép đo: [LONG_DOCUMENT_REPORT.md](LONG_DOCUMENT_REPORT.md).

Bản kiểm tra cập nhật ở http://127.0.0.1:5177 (API 8012), cùng tài khoản/database. Cổng 5175/8011 vẫn có tiến trình cũ vì hệ điều hành không cho dừng; cần khởi động lại từ Terminal đang quản lý tiến trình đó để dùng cổng chuẩn.

## Dữ liệu hiện có
Migration 0002 đã áp dụng với bản sao lưu trước nâng schema. Trước/sau migration giữ nguyên 24 tài liệu, 24 chunks, 3 câu hỏi và 5 kho ẩn danh cũ. Không tự gán dữ liệu cũ cho tài khoản mới. Test migration riêng xác minh backup đọc được, schema mới còn nguồn/chunk và không có liên kết chủ kho tự sinh.

Benchmark dùng database tạm với tám file tổng hợp ngắn hoặc một cẩm nang tổng hợp dài. Riêng cẩm nang đang có trong tài khoản người dùng đã được xác minh hash trước khi lập lại chỉ mục với đường dẫn tiêu đề; giữ nguyên 79 đoạn nguồn và lịch sử. Có tài khoản kiểm thử UI riêng tên “Kiểm thử UI” từ bước kiểm giao diện; đây không phải tài khoản mẫu của sản phẩm.

## Còn lại
Đánh giá độc lập M6, tài liệu đa dạng, kiểm tải và hạ tầng production. Bản hiện tại là ứng dụng local một process; không mô tả là production diện rộng.
