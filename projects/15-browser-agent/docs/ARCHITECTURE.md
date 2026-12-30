# Kiến trúc hệ thống — Mây Pilot (Repo 15)

## 1. Tổng quan vòng lặp trình duyệt

Mây Pilot tổ chức quá trình tự động hóa trình duyệt thành vòng lặp khép kín có kiểm soát an toàn ở mọi bước:

```text
Người dùng / Web Studio (:5190)
   │  POST /api/runs { goal, start_url, browser, headed, require_hitl, provider }
   ▼
FastAPI + PilotService (:8025) ──► SQLite (pilot_runs) + SSE EventBus
   │
   ▼ (Chạy nền trên luồng riêng)
BrowserAgentRunner
   ├── 1. URL/SSRF Firewall (chặn file://, LAN, metadata, cổng nội bộ khác)
   ├── 2. PlaywrightBrowserDriver (Google Chrome / Cốc Cốc có sẵn · profile cách ly)
   └── 3. Vòng lặp tối đa max_steps:
         Observe (DOM + Set-of-Mark [1..N] + PNG Screenshot)
           ──► CAPTCHA Detector (gặp anti-bot thì dừng ngay)
           ──► MultiProviderBrowserPlanner (Gemini / Groq / Ollama / Cloudflare / Heuristic)
           ──► Loop Guard (chặn lặp hành động 2 lần liên tiếp)
           ──► HITL Safety Gate (nhạy cảm -> chụp khoanh đỏ -> tạm dừng chờ Duyệt/Từ chối)
           ──► Execute Action (click / type / select / scroll / navigate / done)
```

## 2. Cơ chế Set-of-Mark (SoM) Grounding

Thay vì ép mô hình AI đoán tọa độ pixel `(x, y)` dễ trượt khi đổi kích thước màn hình:
- `SOM_COLLECT_JS` trong [driver.py](../backend/src/browser_agent/browser/driver.py) duyệt toàn bộ phần tử tương tác hiển thị trong viewport (`a`, `button`, `input`, `select`, `textarea`, `[role="button"]`).
- Mỗi phần tử được gán thuộc tính `data-may-pilot-id="1..N"` cùng nhãn nổi màu vàng ngay trên góc trên-trái của phần tử trước khi chụp ảnh PNG.
- Khi đến bước nhạy cảm cần duyệt HITL, driver gọi lại `observe(..., highlight_element_id=action.element_id)` để vẽ khung viền đỏ phát sáng quanh đúng nút sắp bấm, giúp con người kiểm chứng trực quan trước khi duyệt.

## 3. Đồng bộ hóa HITL, Tiếp quản CAPTCHA & Giữ cửa sổ trực tiếp

- **Cổng duyệt HITL & Tiếp quản CAPTCHA/Đăng nhập:** Luồng Playwright nền gọi `RunEventBus.wait_for_approval(run_id, timeout=300)` dựa trên `threading.Event`. Khi gặp nút nhạy cảm (Thanh toán, Gửi yêu cầu) hoặc tường CAPTCHA/đăng nhập ở chế độ `Hiện cửa sổ thật` (gồm cả `iframe` cross-origin như Bing/Cloudflare Turnstile và phát hiện từ Vision AI), trình duyệt giữ nguyên cửa sổ để bạn thao tác trực tiếp rồi bấm **Duyệt cho bấm** hoặc **Đã xác minh xong — Tiếp tục**.
- **Multimodal Vision & Chống 404 URL (0 AI):** Ở mỗi bước, ảnh PNG Set-of-Mark `[1..N]` được gửi kèm danh sách DOM rút gọn (đã giải mã link chuyển hướng Bing/DuckDuckGo/Google bằng `unwrap_tracking_url`) sang `Gemini Flash-Lite Vision`, `Cloudflare Llama 4 Scout Vision`, `Groq Vision` hoặc `Ollama Qwen2.5-VL`. Trước khi chốt kết quả, bộ kiểm định `_snap_to_verified_url` đối chiếu mọi link trả ra với toàn bộ URL thật đã quan sát để chặn link 404 bị cụt đuôi.
- **Giữ nguyên cửa sổ khi hoàn tất (`keep_open`):** Ở chế độ `Hiện cửa sổ thật`, khi tác vụ hoàn tất (ví dụ đã thêm sản phẩm vào giỏ và vào trang giỏ hàng), cửa sổ Chrome/Cốc Cốc tiếp tục mở để bạn tương tác trực tiếp mà không mất giỏ hàng/phiên; đóng cửa sổ hoặc gọi `POST /api/runs/{id}/close-browser` sẽ giải phóng sạch tài nguyên.
