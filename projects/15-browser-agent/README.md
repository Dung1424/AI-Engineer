# Repo 15 · Mây Pilot — Web Browser Automation Agent

**Mây Pilot** là hệ thống AI tự động hóa trình duyệt thực chiến điều khiển trực tiếp **Google Chrome** hoặc **Cốc Cốc** đã cài sẵn trên máy (không cần tải thêm bản Chromium riêng 180MB) theo vòng lặp chuẩn **Observe (Set-of-Mark `[1..N]`) → Ground → Think → Safety Guard → HITL Pause → Act**.

## Điểm nổi bật

- **Tận dụng trình duyệt có sẵn trên máy:** Playwright kết nối trực tiếp Google Chrome (`channel="chrome"`) hoặc Cốc Cốc (`/Applications/CocCoc.app`) với **hồ sơ tạm cách ly sạch**, không đụng cookie hay mật khẩu cá nhân.
- **Set-of-Mark (SoM) Grounding `[1..N]` + Multimodal Vision nhìn ảnh trực tiếp:** Tự động đánh nhãn số `[1..N]` lên mọi nút bấm, ô nhập, thẻ chọn và liên kết trên màn hình thật, chụp ảnh PNG từng bước rồi **gửi trực tiếp bức ảnh đó kèm DOM rút gọn** cho model Vision (`Gemini 2.0 Flash`, `Cloudflare Llama 4 Scout Vision`, `Groq Llama 4 Scout`, `Ollama Qwen2.5-VL`) để nhận diện nút icon không chữ, popup quảng cáo và hình ảnh sản phẩm.
- **3 lớp An toàn thực chiến:**
  1. **URL & SSRF Firewall:** Chặn tuyệt đối `file://`, `javascript:`, metadata cloud `169.254.169.254`, IP LAN và mọi cổng nội bộ ngoài nhánh `/sandbox*`.
  2. **Cổng phê duyệt HITL (Human-in-the-Loop):** Tự động phát hiện nút nhạy cảm (Thanh toán, Xác nhận đơn, Gửi yêu cầu, Đăng nhập, Xóa tài khoản), khoanh khung đỏ trên ảnh chụp và **tạm dừng tiến trình trình duyệt** chờ con người bấm **Duyệt cho bấm** hoặc **Từ chối & Dừng**.
  3. **CAPTCHA Stop & Loop Guard:** Tự động dừng an toàn khi gặp cổng chống bot (reCAPTCHA, Cloudflare Turnstile) hoặc khi lặp cùng 1 hành động 2 lần liên tiếp.
- **Web Sandbox tích hợp ngay trên `:8025`:** Gồm `Mây Shop` (`/sandbox/`) và `Mây Portal` (`/sandbox/portal`) giúp kiểm chứng đầy đủ tìm kiếm, lọc, sắp xếp, giỏ hàng, trích xuất bảng giá và cổng duyệt HITL.
- **Đa nhà cung cấp LLM + Smart Heuristic:** Hỗ trợ Gemini, Groq, Ollama Local, Cloudflare Workers AI (có circuit breaker khi hết hạn mức 429) và chế độ Smart Heuristic vận hành nhanh 0ms.

## Khởi chạy nhanh

```bash
# 1. Cài đặt Backend Python 3.12 (không cần playwright install chromium)
cd projects/15-browser-agent/backend
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Cài đặt Frontend Vue 3
cd ../frontend
npm install

# 3. Chạy đồng thời Backend (:8025) và Web Studio (:5190)
cd ..
python3 scripts/dev.py
```

- **Web Studio:** `http://127.0.0.1:5190`
- **Backend API & Sandbox:** `http://127.0.0.1:8025/api/health`, `http://127.0.0.1:8025/sandbox/`, `http://127.0.0.1:8025/sandbox/portal`

## Kiểm thử & Golden Eval

```bash
cd projects/15-browser-agent/backend
.venv/bin/pytest tests -v
.venv/bin/may-pilot eval

cd ../frontend
npm test && npm run build
```

## Tài liệu chi tiết

- [Kiến trúc hệ thống](docs/ARCHITECTURE.md)
- [Đặc tả API & SSE](docs/API.md)
- [Kế hoạch triển khai theo mốc](docs/IMPLEMENTATION_PLAN.md)
- [Báo cáo kiểm chứng thực tế](docs/IMPLEMENTATION_REPORT.md)
