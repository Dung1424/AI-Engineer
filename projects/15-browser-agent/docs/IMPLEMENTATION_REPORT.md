# Báo cáo triển khai & Kiểm chứng — Mây Pilot (Repo 15)

## 1. Tổng kết những gì đã xây dựng

- **Backend FastAPI + Playwright (`:8025`):**
  - Điều khiển trực tiếp Google Chrome / Cốc Cốc cài sẵn trên máy bằng hồ sơ tạm cách ly (hỗ trợ cả chạy ngầm lẫn mở cửa sổ thật + **giữ cửa sổ khi xong** để người dùng tương tác tiếp trên giỏ hàng/phiên).
  - **Multimodal Vision + Set-of-Mark `[1..N]`:** gửi ảnh chụp màn hình PNG gắn nhãn `[1..N]` kèm DOM rút gọn sang **Gemini Flash-Lite Vision**, **Cloudflare Llama 4 Scout Vision**, **Groq Vision**, **Ollama Qwen2.5-VL** (tự hạ cấp mượt sang Smart Heuristic khi hết hạn mức).
  - **An toàn & Độ tin cậy thực chiến:** tường lửa URL/SSRF, cổng duyệt HITL khoanh đỏ, **Tiếp quản CAPTCHA / Đăng nhập thủ công** (dò cả `iframe` cross-origin & Vision AI), tự giải mã link chuyển hướng Bing/DuckDuckGo/Google (`unwrap_tracking_url`), bộ kiểm định URL chống 404 (`_snap_to_verified_url`) và tự dọn ảnh PNG khi xóa phiên hoặc chạy eval.
  - Tích hợp sẵn 2 trang Web Sandbox (`/sandbox/` Mây Shop và `/sandbox/portal` Mây Portal) cùng cơ chế chạy máy chủ Sandbox tạm cho kiểm thử độc lập.
  - Lưu toàn bộ lịch sử phiên, bước chạy và dữ liệu rút trích vào SQLite (`runtime/may_pilot.sqlite3`).
- **Frontend Vue 3 Web Studio (`:5190`):**
  - Thiết kế 2 màn hình gọn gàng kiểu Operator: màn hình Khởi chạy căn giữa (1 ô nhiệm vụ + 3 nút bật/tắt Chrome/Cốc Cốc, Live Viewport/Cửa sổ thật, HITL/Vision ảnh + 4 thẻ 1-click) và màn hình Điều khiển 2 cột (65% khung trình duyệt có thanh HITL đỏ / thanh tiếp quản CAPTCHA vàng / thanh giữ cửa sổ xanh lá + Step Replay dạng nút số; 35% Tiến trình gắn nhãn `Vision PNG`, thẻ sản phẩm có nút **Mở ↗**, Bảng dữ liệu tải CSV và Luồng SSE).

## 2. Kết quả kiểm chứng

- **Backend `pytest`:** `7/7` bài kiểm thử đạt (URL/SSRF Firewall, HITL Sensitive Gate, CAPTCHA & Loop Guard, luồng Duyệt & Từ chối HITL + tự dọn ảnh PNG trên Chrome thật với Mây Shop, trích xuất 4 dòng bảng giá Mây Portal, payload Multimodal Vision Gemini/Cloudflare, giải mã link Bing/DDG + kiểm định chống 404 URL, API health/sandbox/eval).
- **Golden Eval (`may-pilot eval`):** `4/4` kịch bản thực chiến đạt 100% trên Google Chrome có sẵn (chạy ảnh trong thư mục tạm, không làm phình `runtime/screenshots/`).
- **Frontend (`npm test && npm run build`):** Vitest đạt 100%, `vue-tsc` và `vite build` không có lỗi kiểu hay lỗi đóng gói.
