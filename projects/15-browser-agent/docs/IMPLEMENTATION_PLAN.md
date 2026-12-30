# Kế hoạch Mây Pilot — Repo 15
Bản chỉnh sau review: 1
Trạng thái: **Bản Web Browser Automation Agent hoàn chỉnh điều khiển trực tiếp Google Chrome / Cốc Cốc có sẵn trên máy (0MB tải thêm) · Set-of-Mark [1..N] · 3 lớp An toàn (URL/SSRF Firewall, Cổng duyệt HITL khoanh đỏ, CAPTCHA & Loop Guard) · Web Sandbox nội bộ · Live Viewport SSE + Step Replay · Golden Eval 4/4 và Vue 3 Web Studio 8025/5190**

## 1. Đích đến của bản đầu tiên
Mây Pilot xây dựng hoàn chỉnh một **Web Browser Automation Agent** thực chiến theo phong cách Operator / Browser-Use chạy ngay trên máy cá nhân bằng **Google Chrome hoặc Cốc Cốc đã cài sẵn** (hồ sơ tạm cách ly sạch, không cần tải thêm 180MB Chromium). Agent vận hành theo vòng lặp **Observe (Set-of-Mark `[1..N]` + PNG) → Think (Đa nhà cung cấp LLM + Smart Heuristic) → Guard (URL/SSRF Firewall + CAPTCHA/Loop Guard + Cổng duyệt HITL khoanh đỏ) → Act**, phát trực tiếp Live Viewport & Step Replay qua SSE về Web Studio và xuất dữ liệu web thành JSON/CSV.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Tận dụng Chrome & Cốc Cốc có sẵn bằng hồ sơ cách ly, Set-of-Mark `[1..N]`, chụp ảnh PNG từng bước, URL/SSRF Firewall, Cổng duyệt HITL khoanh đỏ qua `threading.Event`, CAPTCHA/Loop Guard | Tự động ghi kịch bản Playwright tái sử dụng nhiều lần và chạy song song nhiều phiên Chrome cùng lúc |
| Web Sandbox tích hợp (`Mây Shop` & `Mây Portal` trên `:8025`), Đa nhà cung cấp LLM (Gemini/Groq/Ollama/Cloudflare/Heuristic), Vue 3 Studio (`:5190`) có Live Viewport + Step Replay + JSON/CSV, CLI `may-pilot` & Golden Eval 4/4 | Xác thực nhiều người dùng và tích hợp lưu ảnh lên kho đối tượng đám mây |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Playwright Chrome/Cốc Cốc + Set-of-Mark + 3 lớp An toàn + Web Studio | Điều khiển trình duyệt cài sẵn, nhãn `[1..N]`, khoanh đỏ HITL, `RunEventBus` SSE + `threading.Event`, `RunRepository` SQLite, Web Sandbox `:8025` và Vue 3 Studio `:5190` | Xuất kịch bản thử nghiệm định dạng Python tự động |
| Kiểm chứng & tích hợp học liệu | `pytest` (`5/5`), `may-pilot eval` (`4/4`), Vitest + `vue-tsc && vite build` và đồng bộ đầy đủ lên AI Path | Mở rộng bộ kịch bản kiểm thử thêm nhiều trang thương mại điện tử |

### Một hành trình để nghiệm thu
1. Chạy `python3 scripts/dev.py` để bật đồng thời FastAPI + Web Sandbox (`8025`) và Mây Pilot Web Studio (`5190`).
2. Kiểm tra danh sách trình duyệt có sẵn (`Google Chrome`, `Cốc Cốc`) trên thanh bên trái, chọn kịch bản 1-click **Mây Shop HITL** và bấm `Chạy Agent`.
3. Theo dõi trình duyệt thật lọc danh mục Bàn phím, sắp xếp giá thấp đến cao, thêm Akko 3068B Plus vào giỏ hàng, mở khung thanh toán rồi tự dừng với **ảnh chụp khoanh khung đỏ** quanh nút `Xác nhận thanh toán đơn hàng`.
4. Bấm `Duyệt cho bấm` trên thẻ đỏ HITL để nhận biên lai `#MP-2026-8801` (hoặc chạy lại và bấm `Từ chối & Dừng` để xác nhận trình duyệt dừng an toàn).
5. Kéo thanh `Step Replay` xem lại ảnh chụp từng bước, thử kịch bản **Mây Portal** tải dữ liệu CSV và chạy `Golden Eval 4/4`.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Web Studio (5190): Live Viewport + Step Replay + Thẻ HITL"] --> API["FastAPI REST & SSE (8025) + Web Sandbox (/sandbox/*)"]
  API --> SVC["PilotService & RunEventBus (HITL threading.Event)"]
  SVC --> LOOP["BrowserAgentRunner (Observe -> Think -> Guard -> Act)"]
  LOOP --> SAFE["URL/SSRF Firewall + CAPTCHA Detector + Loop Guard (0 AI)"]
  LOOP --> DRV["PlaywrightBrowserDriver: Chrome/Cốc Cốc có sẵn + Set-of-Mark [1..N]"]
  LOOP --> PLN["MultiProviderBrowserPlanner (Gemini/Groq/Ollama/Cloudflare/Heuristic)"]
  LOOP --> HITL["Cổng duyệt HITL: Khoanh đỏ -> Chờ Duyệt / Từ chối"]
  SVC --> DB[("SQLite pilot_runs + runtime/screenshots/*.png")]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Miền & Tường lửa An toàn | Định nghĩa schema dữ liệu, tường lửa URL/SSRF, phát hiện nút nhạy cảm HITL, CAPTCHA Detector và Loop Guard. | Không khởi tạo trình duyệt hay gọi HTTP ngoài; chỉ xử lý dữ liệu thuần trong `domain/`. |
| Trình điều khiển Trình duyệt & Sandbox | Điều khiển Chrome/Cốc Cốc có sẵn qua Playwright, gắn nhãn Set-of-Mark `[1..N]`, chụp ảnh PNG và phục vụ Web Sandbox nội bộ. | Chịu trách nhiệm tương tác DOM/Playwright trong `browser/` và HTML mẫu trong `sandbox/`; không chứa logic chọn bước. |
| Bộ lập kế hoạch & Vòng lặp Agent | Phối hợp đa nhà cung cấp LLM (Gemini, Groq, Ollama, Cloudflare, Heuristic) và thực thi vòng lặp Observe → Think → Guard → Act. | Gọi trình điều khiển trình duyệt và tường lửa qua giao diện rõ ràng trong `agent/`; không phụ thuộc FastAPI. |
| Dịch vụ, Lưu trữ & Giao diện Web | Điều phối phiên chạy nền, cổng đồng bộ HITL, kênh SSE, lưu SQLite, API FastAPI, CLI và giao diện Vue 3 Studio. | Kết nối người dùng với vòng lặp Agent qua `services/`, `storage/`, `api/` và `frontend/`. |

## 3. Các mốc
### M0 — Khung dự án & Tự nhận diện trình duyệt có sẵn trên máy
**Trạng thái:** completed — Khởi tạo gói `browser_agent`, cài Playwright trên Python 3.12 không tải Chromium riêng và kiểm chứng mở Google Chrome & Cốc Cốc thành công.

**Qua mốc:** `may-pilot browsers` nhận diện trình duyệt cài sẵn và Playwright mở trang kiểm thử trả về tiêu đề chính xác.

### M1 — Miền dữ liệu Pydantic & 3 lớp An toàn (0 AI)
**Trạng thái:** completed — Hoàn thiện `schemas.py` và `safety.py` với `is_allowed_browser_url`, `detect_sensitive_action`, `detect_captcha_wall` và `is_repeated_action`.

**Qua mốc:** Kiểm thử đơn vị chặn 4/4 URL nguy hiểm, phát hiện nút thanh toán nhạy cảm, bắt CAPTCHA và chặn lặp hành động 2 lần liên tiếp.

### M2 — Trình điều khiển Playwright, Set-of-Mark [1..N] & Web Sandbox
**Trạng thái:** completed — Xây dựng `PlaywrightBrowserDriver` với hồ sơ tạm cách ly, `SOM_COLLECT_JS` gắn nhãn `[1..N]` + khoanh đỏ HITL, cùng `Mây Shop` và `Mây Portal`.

**Qua mốc:** Driver chụp ảnh PNG gắn nhãn `[1..N]` rõ nét và thực thi thành công thao tác lọc, chọn, điền biểu mẫu trên Sandbox.

### M3 — Bộ lập kế hoạch đa nhà cung cấp LLM & Smart Heuristic
**Trạng thái:** completed — Triển khai `MultiProviderBrowserPlanner` hỗ trợ Gemini, Groq, Ollama, Cloudflare (có Circuit Breaker 429) và Smart Heuristic Navigator chạy 0ms.

**Qua mốc:** Planner trả về đúng `AgentAction` có cấu trúc và tự hạ cấp mượt mà khi nhà cung cấp LLM chạm giới hạn 429.

### M4 — Vòng lặp BrowserAgentRunner & Cổng đồng bộ HITL
**Trạng thái:** completed — Kết nối vòng lặp Observe → Think → Guard → HITL Pause → Act với `RunEventBus` (`threading.Event`) và lưu lịch sử vào SQLite `RunRepository`.

**Qua mốc:** Phiên Mây Shop trên Chrome thật tạm dừng đúng 1 lần trước nút thanh toán, chạy tới biên lai `#MP-2026-8801` khi duyệt và dừng an toàn khi từ chối.

### M5 — FastAPI REST, SSE Stream, Web Sandbox & CLI `may-pilot`
**Trạng thái:** completed — Hoàn thiện toàn bộ endpoint `/sandbox/*`, `/api/health`, `/api/tasks`, `/api/runs`, `/approve`, `/cancel`, `/stream`, `/screenshots`, `/eval` và CLI.

**Qua mốc:** `TestClient` xác nhận toàn bộ endpoint trả `200 OK` và phục vụ ảnh chụp chống path traversal an toàn.

### M6 — Mây Pilot Web Studio (Vue 3 · Live Viewport + Step Replay)
**Trạng thái:** completed — Xây dựng giao diện 2 cột trên cổng `5190` với kịch bản mẫu 1-click, chọn trình duyệt/chế độ, Live Viewport, thẻ duyệt HITL đỏ, Step Replay và xuất JSON/CSV.

**Qua mốc:** `npm test` (Vitest) và `npm run build` (`vue-tsc --noEmit && vite build`) đạt 100% không lỗi.

### M7 — Golden Eval 4/4, Tài liệu & Tích hợp AI Path
**Trạng thái:** completed — Hoàn thiện `may-pilot eval` (4/4 kịch bản thực chiến trên Chrome thật với máy chủ Sandbox tạm độc lập), bộ tài liệu đầy đủ và đồng bộ lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `pytest` (`5/5`), `may-pilot eval` (`4/4`), Frontend test/build và toàn bộ test/build của `learning-app` đều đạt 100%.
