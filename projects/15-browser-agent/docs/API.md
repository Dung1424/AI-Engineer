# Đặc tả API & Luồng SSE — Mây Pilot (:8025)

## 1. Web Sandbox tích hợp

| Phương thức | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/sandbox/` | Cửa hàng thử nghiệm **Mây Shop** (tìm kiếm, lọc danh mục, sắp xếp giá, giỏ hàng, nút nhạy cảm *Xác nhận thanh toán đơn hàng*). |
| `GET` | `/sandbox/portal` | Cổng dịch vụ **Mây Portal** (bảng giá 4 gói Cloud GPU 2026 + biểu mẫu *Gửi yêu cầu triển khai*). |

## 2. REST API điều khiển Agent

| Phương thức | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/api/health` | Kiểm tra trạng thái dịch vụ, danh sách trình duyệt đã cài trên máy (`chrome`, `coccoc`) và danh sách provider LLM sẵn sàng. |
| `GET` | `/api/tasks` | Lấy danh sách 4 kịch bản mẫu 1-click. |
| `GET` | `/api/runs` | Lấy danh sách tối đa 30 phiên chạy gần nhất từ SQLite. |
| `POST` | `/api/runs` | Tạo và chạy nền 1 phiên tự động hóa trình duyệt mới. |
| `GET` | `/api/runs/{run_id}` | Lấy đầy đủ trạng thái, danh sách bước, dữ liệu rút trích, thông tin chờ duyệt HITL và sự kiện SSE. |
| `POST` | `/api/runs/{run_id}/approve` | Gửi quyết định HITL `{ "approved": true|false, "note": "..." }` cho phiên đang chờ duyệt nút nhạy cảm (`awaiting_approval`) hoặc đang tạm dừng chờ người dùng xác minh CAPTCHA/đăng nhập (`blocked_captcha`). |
| `POST` | `/api/runs/{run_id}/cancel` | Gửi tín hiệu dừng an toàn tới luồng trình duyệt. |
| `POST` | `/api/runs/{run_id}/close-browser` | Đóng cửa sổ trình duyệt đang giữ mở cho người dùng tiếp quản (`keep_open`) mà vẫn giữ nguyên trạng thái `completed`. |
| `POST` | `/api/runs/{run_id}/interact` | Gửi thao tác `click(x, y)` / `type` / `key` / `scroll` từ xa ngay trên khung `Live Viewport` (hoạt động cả khi chạy ngầm `headless`). |
| `GET` | `/api/runs/{run_id}/export-script` | Tải kịch bản Python Playwright độc lập (`may_pilot_<run_id>.py`) để chạy lại quy trình 0 token AI. |
| `DELETE` | `/api/runs` | Dọn sạch toàn bộ lịch sử phiên đã xong khỏi SQLite cùng toàn bộ ảnh PNG tương ứng. |
| `POST` | `/api/profile/reset` | Xóa sạch cookie & phiên đăng nhập trong hồ sơ riêng của Mây Pilot (`runtime/browser_profiles/`). |
| `DELETE` | `/api/runs/{run_id}` | Hủy (nếu đang chạy), xóa phiên khỏi SQLite và tự động dọn sạch toàn bộ ảnh PNG của phiên trong `runtime/screenshots/`. |
| `GET` | `/api/screenshots/{filename}` | Trả ảnh chụp PNG Set-of-Mark hoặc ảnh khoanh đỏ HITL (có kiểm tra chống path traversal). |
| `POST` | `/api/eval` | Chạy bộ kiểm thử chuẩn Golden Eval 4/4 kịch bản thực chiến. |

## 3. Luồng sự kiện thời gian thực (SSE)

- Endpoint: `GET /api/runs/{run_id}/stream`
- Sự kiện `snapshot`: gửi toàn bộ trạng thái ban đầu của phiên ngay khi kết nối.
- Sự kiện `pilot`: phát mỗi khi Agent hoàn tất quan sát bước mới (`step_observed`), thực thi hành động (`step_executed`), tạm dừng duyệt HITL (`awaiting_approval`), nhận quyết định duyệt (`approval_decided`), dừng do CAPTCHA (`blocked_captcha`) hoặc hoàn tất (`run_completed`).
- Sự kiện `done`: đóng luồng khi phiên kết thúc.
