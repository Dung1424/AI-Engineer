# Kế hoạch Mây Research — Repo 14
Bản chỉnh sau review: 2
Trạng thái: **Bản Mini Anthropic Orchestrator–Worker Deep Research hoàn chỉnh (Effort Scaling đẻ động 2–5 Subagent · Cổng duyệt kế hoạch HITL · Model Routing 70B + 8B · Nén ngữ cảnh cô lập · Dynamic Follow-up · Citation Verifier 0 AI tự mở T-FIX · Tường lửa SSRF · Golden Eval 4/4 và Vue 3 Web Studio 8024/5189)**

## 1. Đích đến của bản đầu tiên
Mây Research tái hiện gọn gàng kiến trúc **Orchestrator–Worker Multi-Agent Deep Research** của Anthropic trên máy cá nhân: nhận **bất kỳ câu hỏi mở nào**, để **Lead Orchestrator (70B)** tự đánh giá độ phức tạp (**Effort Scaling**) và đẻ động **2–5 Subagent**, dừng ở cổng **Human-in-the-Loop (HITL)** cho bạn chỉnh sửa/duyệt kế hoạch trước khi chạy, thả các Subagent chạy **song song trong cửa sổ ngữ cảnh cô lập** (tìm web thật DuckDuckGo/Bing + đọc sâu qua tường lửa SSRF + **Context Compression** bằng **Worker 8B**), kiểm tra lỗ hổng để tự đẻ tối đa 1 nhánh bổ sung (`SA-FOLLOWUP`), tổng hợp báo cáo và để **Citation Verifier (0 AI)** đối chiếu từng mã `[S#]` tự mở `T-FIX` khi phát hiện lỗi.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Effort Scaling (2–5 Subagent), Cổng duyệt kế hoạch HITL (SQLite checkpoint), Fan-out song song cô lập + Nén ngữ cảnh, Dynamic Follow-up tối đa 1 vòng, Model Routing 70B/8B + Circuit Breaker 429, Citation Verifier (0 AI) + T-FIX | Tích hợp thêm Search API trả phí (Tavily/Exa) và hỗ trợ đọc PDF nhiều trăm trang |
| Sân khấu Mô phỏng động 2–5 Subagent + Auto Kanban 4 cột + 3 góc nhìn tập trung + Golden Eval 4/4 + CLI `may-crew` | Truy vết tập trung sang LangSmith/Arize Phoenix |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Orchestrator–Worker + HITL + Compression + SSE | Effort Scaling, `awaiting_approval` checkpoint, `ThreadPoolExecutor` Subagents, DuckDuckGo/Bing + SSRF Firewall, Context Compression, Gap Follow-up, Citation Verifier + `T-FIX`, FastAPI SSE (`8024`) và Vue 3 (`5189`) | Search API trả phí và xuất slide tự động |
| Kiểm chứng & bàn giao | Toàn bộ `pytest` (`7/7`), Golden Eval (`4/4`), Vitest + `vue-tsc && vite build` và đồng bộ đầy đủ lên AI Path | Mở rộng benchmark đa ngôn ngữ |

### Một hành trình để nghiệm thu
1. Chạy `python3 scripts/dev.py` để bật đồng thời FastAPI (`8024`) và Mây Research Web Studio (`5189`).
2. Nhập bất kỳ câu hỏi mở nào (hoặc bấm 1 câu hỏi gợi ý), giữ bật `Duyệt kế hoạch (HITL)` và bấm `Lập kế hoạch Subagent`.
3. Kiểm tra bản kế hoạch Effort Scaling ở trạng thái `Chờ duyệt kế hoạch`, thử sửa tên/từ khóa hoặc bấm `+ Thêm Subagent`, rồi bấm `Duyệt & Chạy song song`.
4. Theo dõi các Subagent chạy đồng thời, nén ngữ cảnh (`Nén X%`), tự đẻ nhánh bổ sung nếu thiếu nguồn và Citation Verifier kiểm định `[S#]`.
5. Mở Báo cáo Deep Research, bấm mã `[S1]` đối chiếu trích đoạn gốc và chạy `Golden Eval (4/4)`.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Web Studio (5189): Dynamic Stage + HITL Plan + Auto Kanban"] --> API["FastAPI REST & SSE (8024) + ResearchService"]
  API --> PLAN["Lead Orchestrator (70B): Effort Scaling (2–5 Subagent)"]
  PLAN --> HITL["Cổng duyệt HITL (SQLite awaiting_approval)"]
  HITL --> FANOUT["Fan-out Song song: SA-1..SA-k (Worker 8B · Context cô lập)"]
  FANOUT --> GAP["Gap Check -> Tự đẻ SA-FOLLOWUP (tối đa 1 vòng)"]
  GAP --> SYNTH["Lead Synthesizer (70B): Tổng hợp từ bản nén sạch"]
  SYNTH --> CITE["Citation Verifier (0 AI): Đối chiếu [S#] & Khớp ngữ nghĩa"]
  CITE -->|"REVISE -> Tự tạo T-FIX"| SYNTH
  CITE -->|"APPROVE -> Done"| DB[("SQLite RunRepository + Markdown + Golden Eval")]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| API & Giao diện Web Studio | Tiếp nhận câu hỏi mở, hiển thị cổng duyệt kế hoạch HITL, phát SSE trực tiếp cho Sân khấu Subagent động & Auto Kanban, hiển thị Báo cáo có trích dẫn bấm xem nguồn gốc | Không chứa logic chia nhánh hay kiểm định trích dẫn; mọi thay đổi trạng thái đi qua REST/SSE của máy chủ |
| Điều phối Orchestrator–Worker & Model Routing | Thực hiện Effort Scaling, chạy song song 2–5 Subagent cô lập, nén ngữ cảnh (Worker 8B), kiểm tra lỗ hổng đẻ `SA-FOLLOWUP`, tổng hợp báo cáo (Lead 70B) và quản lý Circuit Breaker `429` | Không trực tiếp ghi SQLite hay bỏ qua lớp kiểm tra SSRF ở `tools/` |
| Công cụ Web thật & Chống SSRF | Tìm kiếm web thật DuckDuckGo/Bing (`ddgs`), đọc sâu HTML sạch qua tường lửa `is_safe_public_url`, đọc tài liệu nội bộ và bọc bộ kiểm định nguồn | Mọi URL công khai đều qua kiểm tra SSRF trước khi mở HTTP |
| Miền dữ liệu & Kiểm định Trích dẫn (0 AI) | Khóa chặt schema Pydantic (`ResearchPlan`, `SubagentBrief`, `DeepResearchReport`, `CitationVerdict`), đối chiếu 100% mã `[S#]` + độ khớp từ khóa câu–nguồn và danh sách câu hỏi khởi tạo | Thuần Python xác định, 0 phụ thuộc mạng hay DB |
| Lưu trữ SQLite & Dịch vụ Eval | Lưu nguyên tử `RunRecord` (gồm checkpoint chờ duyệt HITL), quản lý Pub/Sub SSE + cờ hủy phiên và chạy bộ 4 bài Golden Eval | Chỉ phụ trách vòng đời phiên, lưu trữ và đánh giá |

## 3. Các mốc
### M0 — Khung dự án, Model Routing 2 tầng & Circuit Breaker 429
**Trạng thái:** completed — Thiết lập cấu hình Model Routing (`Lead 70B` + `Worker 8B`) trên Cloudflare Workers AI kèm Circuit Breaker ngắt nhanh khi gặp `HTTP 429`.

**Qua mốc:** `may-crew init-db` và `GET /api/health` trả `200 OK` kèm `lead_model` và `worker_model`.

### M1 — Miền dữ liệu Pydantic, Công cụ Web thật & Tường lửa SSRF
**Trạng thái:** completed — Hoàn thiện schema `ResearchPlan`, `SubagentBrief`, `DeepResearchReport`, tìm kiếm `ddgs` (DuckDuckGo → Bing fallback), đọc sâu HTML và tường lửa `is_safe_public_url`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `test_ssrf_firewall_blocks_internal_targets` và tìm web thật vượt qua 100%.

### M2 — Citation Verifier độc lập (0 AI) & Khớp từ khóa câu–nguồn
**Trạng thái:** completed — Xây dựng `verify_deep_research_report` bắt mã nguồn ảo `[S99]`, nhận định định lượng thiếu nguồn và chấm tỷ lệ khớp từ khóa câu–nguồn (`claim_overlap_pct`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `test_citation_verifier_catches_fake_tags_and_weak_matches` xanh 100%.

### M3 — Orchestrator–Worker (Effort Scaling, HITL Plan, Fan-out Compression & Follow-up)
**Trạng thái:** completed — Đẻ động 2–5 Subagent theo độ khó, tạm dừng `awaiting_approval` chờ người duyệt, chạy song song nén ngữ cảnh cô lập, kiểm tra lỗ hổng đẻ `SA-FOLLOWUP` và tự sinh `T-FIX` khi Citation Verifier trả `REVISE`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `test_effort_scaling_adapts_subagent_count_to_complexity`, `test_hitl_plan_approval_and_context_compression` và `test_dynamic_followup_subagent_and_citation_revision_loop` xanh 100%.

### M4 — Auto Kanban động, SSE Live Stream, SQLite & CLI
**Trạng thái:** completed — Cập nhật `RunRepository` lưu checkpoint HITL, `RunEventBus` phát SSE sống và CLI `may-crew`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `test_fastapi_endpoints_hitl_stream_and_eval` xanh 100%.

### M5 — Giao diện Mây Research Web Studio (Vue 3 · 5189)
**Trạng thái:** completed — Xây dựng Sân khấu Mô phỏng động 2–5 Subagent (`AgentSimulationStage.vue`), Hộp duyệt/chỉnh sửa kế hoạch HITL, Auto Kanban có nhãn `Lead 70B` / `Worker 8B` / `0 AI`, Báo cáo Deep Research có chỉ số Context Compression và dialog xem đoạn trích gốc.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** Vitest (`1/1`) và `vue-tsc --noEmit && vite build` xanh 100%.

### M6 — Mở rộng Search API chuyên dụng & Truy vết phân tán (Mở cho giai đoạn sau)
**Trạng thái:** planned — Bổ sung adapter Tavily/Exa và xuất trace OpenTelemetry sang Phoenix/LangSmith.

**Qua mốc:** Hỗ trợ cấu hình provider tìm kiếm qua biến môi trường.

### M7 — Golden Eval 4/4, Kiểm thử Toàn diện & Đồng bộ AI Path
**Trạng thái:** completed — Hoàn thiện bộ 4 bài Golden Eval (`Effort Scaling`, `HITL + Compression`, `Citation Reflection`, `SSRF Firewall`), `7/7` pytest Backend, `1/1` Vitest Frontend và đồng bộ đầy đủ lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `may-crew eval` đạt `4/4` (`pass_rate=1.0`) và toàn bộ test suite của `learning-app` xanh 100%.
