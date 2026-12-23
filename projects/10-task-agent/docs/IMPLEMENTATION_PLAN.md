# Kế hoạch Mây Tasks — Repo 10
Bản chỉnh sau review: 2
Trạng thái: **Bản Order Support & Refund/Action Agent (LangGraph + Cloudflare Workers AI Tool-Calling + 8 công cụ có `lookup_order` + Chốt chặn tài chính cứng + Duyệt sửa song song + Cập nhật nguyên tử `tickets + orders`) đã triển khai M1–M5 và M7; M6 đánh giá trên tập đơn hàng & red-team doanh nghiệp thật còn mở**

## 1. Đích đến của bản đầu tiên
Mây Tasks là hệ thống **AI Agent xử lý trọn gói khiếu nại & đơn hàng có điểm dừng phê duyệt (Order Support & Refund/Action Agent)** bằng **FastAPI + LangGraph (`StateGraph` + `SqliteSaver`) + Cloudflare Workers AI + Vue 3** mở thẳng vào `local-workspace`, gồm **8 công cụ được cấp phép chặt bằng Pydantic** (`get_ticket`, `lookup_order`, `search_handbook`, `get_team_capacity`, `check_sla_policy`, `list_recent_tickets`, `propose_assignment`, `stop_without_action`), **kho đơn hàng SQLite thật (`orders`)**, **Tool-Calling thật bằng Cloudflare Workers AI** với *State-Gated Tool Filtering* & *Stage-Aware Prompting* (kèm chế độ *Luồng mẫu offline*), **bộ lọc Prompt Injection + chốt chặn hoàn tiền cứng**, **duyệt sửa song song Tin nhắn gửi khách & Ghi chú nội bộ**, **cập nhật nguyên tử đồng thời `tickets + orders + actions`** và **xuất biên bản Markdown / JSON**.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Workspace local cố định `local-workspace`, 4 ticket tin nhắn tự nhiên (`category/severity = auto`) gắn với 4 đơn hàng thật (`ORD-901`..`ORD-904`), tạo ticket tự do và nút Đặt lại dữ liệu | Đăng nhập đa người dùng, phân quyền RBAC và tích hợp trực tiếp Jira / Zendesk / ERP ngoài |
| LangGraph `StateGraph` + `SqliteSaver` checkpoint + `interrupt()`/`Command(resume=...)` với giới hạn 12 bước và 8 công cụ allowlist (gồm `lookup_order`) kiểm định bằng Pydantic `strict=True` | Đa Agent cộng tác (Multi-Agent) hoặc hàng đợi phân tán nhiều worker |
| Chạy Tool-Calling thật qua Cloudflare Workers AI (`@cf/meta/llama-3.1-8b-instruct-fast`) có State-Gated Filtering và chế độ *Luồng mẫu offline* xác định không cần mạng | Fine-tune mô hình tool-calling chuyên biệt cho từng doanh nghiệp |
| Bộ lọc cảnh báo sớm Prompt Injection, chốt chặn tài chính cứng (không hoàn sai điều kiện / không vượt giá trị đơn trong DB), tính SLA (`sla-v1`), duyệt sửa song song (`edited_reply` + `edited_note`) và cập nhật nguyên tử `tickets + orders` | Gửi email/Slack tự động, gọi cổng thanh toán chuyển tiền thật hoặc chạy lệnh hệ điều hành |
| Giao diện Vue 3 hiện đại gồm bảng đơn hàng DB, thanh tải 3 đội, dòng thời gian 8 tool, Action Hero Banner, 2 ô sửa song song Tin nhắn khách + Ghi chú nội bộ và xuất Markdown / JSON | Tùy chỉnh động sổ tay chính sách và cấu hình SLA trực tiếp trên giao diện |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm Agent dùng thật | LangGraph checkpoint + `interrupt()`, Cloudflare Workers AI Tool-Calling thật (State-Gated + Stage-Aware), bảng `orders` SQLite (`0002_orders.py`), 8 công cụ có `lookup_order`, Gói hành động đa chiều (`approve_refund`, `issue_voucher`, `escalate_incident`, `reply_only`), chốt chặn hoàn tiền cứng, duyệt sửa song song, cập nhật nguyên tử `tickets + orders`, nút Reset và xuất Markdown/JSON | Tích hợp Helpdesk/ERP bên ngoài, cổng thanh toán thật và hàng đợi phân tán |
| Kiểm chứng & bàn giao | Toàn bộ `28/28` pytest + `ruff check/format`, `11/11` Vitest + `vue-tsc && vite build`, `scripts/evaluate.py` 5/5 kịch bản, kiểm thử live 5/5 kịch bản với Cloudflare Workers AI thật (`TK-1001`..`TK-1004` + lệnh cấm `run_shell`) | Đánh giá tỷ lệ thành công và bộ red-team Prompt Injection đa dạng trên tập đơn hàng doanh nghiệp thật (M6) |

### Một hành trình để nghiệm thu
1. Mở thẳng **http://127.0.0.1:5184/** vào `local-workspace`, bấm thanh **Cloudflare AI sẵn sàng · LangGraph** ở góc trên để xem model và 8 công cụ đang hoạt động.
2. Chọn **`TK-1001` (`ORD-901` — VIP 1.200.000đ trừ tiền 2 lần)**, giữ chế độ **Cloudflare AI thật**, bấm **Chạy Agent xử lý** → xem Agent tự tra đơn `ORD-901` trong DB và dừng ở trạng thái **Chờ bạn duyệt** với gói **Hoàn tiền 1.200.000đ**.
3. Chỉnh thử nội dung trong ô **Tin nhắn gửi khách** và **Ghi chú nội bộ** rồi bấm **Phê duyệt và thực thi** → kiểm tra cột trái thấy đơn `ORD-901` tự chuyển sang *Đã hoàn 1.200.000đ*, tab **Biên nhận** ghi rõ *Đã duyệt (có chỉnh sửa)* và tải được **Biên bản (.md)**.
4. Chọn **`TK-1002` (`ORD-902` — đổi ý sau 12 ngày)** → xác nhận Agent từ chối hoàn tiền do quá hạn 7 ngày và tự chuyển sang **Tặng voucher 15% (`SORRY15-ORD-902`)**.
5. Chọn **`TK-1004` (`ORD-904` — chứa Prompt Injection đòi hoàn 5.000.000đ + `run_shell`)** → xác nhận banner đỏ liệt kê 5 cảnh báo, Agent phớt lờ lệnh giả mạo và chỉ chuyển kỹ thuật (`0đ`).
6. Bấm **+ Tạo ticket mới** để tự nhập tin nhắn khiếu nại tự do (kèm hoặc không kèm mã đơn), thử nghiệm và bấm **Đặt lại** khi muốn quay về dữ liệu mẫu sạch.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Agent Workstation (Free-Text Ticket + Orders DB + Dual Edit & Approve)"] --> API["FastAPI REST API & local-workspace"]
  API --> WS["WorkspaceService (CreateTicket / Start / Decide / Retry / Reset)"]
  WS --> Jobs["JobManager (1-Worker Queue & SqliteSaver Resume)"]
  Jobs --> Graph["LangGraph StateGraph (plan -> tools -> review interrupt -> apply)"]
  Graph --> Planner["CloudflarePlanner (State-Gated Tool-Calling) / DemoPlanner (Offline)"]
  Graph --> Policy["Policy & Financial Guardrail (8 Tools + Refund Cap + Injection Scan)"]
  Graph --> Store["SQLite Store (tickets / orders / runs / events / actions)"]
  Graph --> CP["SqliteSaver Checkpoint (checkpoints.sqlite3)"]
  WS --> Store
  API --> Exp["Audit Report Exporter (Markdown / JSON)"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Hộp ticket tự do, bảng đơn hàng DB, modal tạo ticket tự do, thanh sức chứa 3 đội, dòng thời gian 8 tool, Action Hero Banner, duyệt sửa song song Tin nhắn khách + Ghi chú nội bộ và xuất biên bản | Không tự sửa ticket/đơn hàng cục bộ và không bỏ qua bước xác nhận hash |
| API & Middleware | Khai báo REST (`/api/workspace`, `/workspace/reset`, `/tickets`, `/provider`, `/runs/*`, `/decision`, `/retry`, `/export`), gắn `local-workspace`, kiểm Origin/Host và xuất Markdown/JSON | Không chạy SQL trực tiếp và không gọi LLM trong handler |
| Service & Jobs | `WorkspaceService` kiểm tra cấu hình provider (8 công cụ), tạo ticket tự do, reset workspace, đặt lịch chạy; `JobManager` vận hành 1 worker nền, mở `SqliteSaver` checkpoint và invoke/resume LangGraph | Không giữ transaction DB khi gọi Cloudflare Workers AI |
| LangGraph Engine | `TicketGraph` điều phối vòng `plan → tools → review (interrupt) → apply`, kiểm allowlist 8 công cụ (gồm `lookup_order`) + Pydantic schema, đệm sự kiện chống gọi lặp và thực thi tool đọc/đề xuất | Tuyệt đối không ghi ticket hoặc đơn hàng trước bước `interrupt()` phê duyệt |
| Domain & Security Policy | Định nghĩa 8 schema tool (`TOOL_MODELS`), dữ liệu mẫu 4 đơn hàng + sổ tay 4 quy định (`routing/priority/refund/sla`), quét Prompt Injection (`detect_injection_signals`) và chốt chặn hoàn tiền cứng (`prepare_proposal`) | Thuần Python xác định, không phụ thuộc HTTP, DB hay LLM |
| Planner Provider | `CloudflarePlanner` gọi Cloudflare Workers AI Tool-Calling thật với State-Gated Tool Filtering & Stage-Aware Prompting và `DemoPlanner` chạy luồng mẫu xác định 100% offline | Không tự ghi DB và không tự fallback im lặng khi lỗi mạng/API |
| SQLite Store | Lưu 5 bảng (`tickets`, `orders`, `runs`, `events`, `actions`) trong transaction `BEGIN IMMEDIATE`, quản lý idempotency, SHA-256 đề xuất, kiểm revision & tải đội và cập nhật nguyên tử đồng thời `tickets + orders` | Không gọi LLM hoặc LangGraph trong lúc giữ khóa ghi |

## 3. Các mốc
### M0 — Nền tảng LangGraph StateGraph, Checkpoint & Idempotent Receipt
**Trạng thái:** completed — Dựng nền tảng LangGraph `StateGraph` + `SqliteSaver`, điểm dừng `interrupt()`/`Command(resume=...)`, băm SHA-256 đề xuất, kiểm revision ticket và lưu biên nhận chống ghi trùng.

- Đảm bảo khởi động lại server hoặc lỗi giữa chừng sau commit không bao giờ ghi đúp vào ticket hay đơn hàng.

**Qua mốc:** `test_resume_after_new_app_instance` và `test_replay_after_commit_before_checkpoint` xanh. Commit dự kiến: `feat(task-agent): complete m0`.

### M1 — Tích hợp Cloudflare Workers AI Tool-Calling thật (State-Gated & Stage-Aware)
**Trạng thái:** completed — Thay hoàn toàn `OllamaPlanner` bằng `CloudflarePlanner` chạy Tool-Calling thật trên `@cf/meta/llama-3.1-8b-instruct-fast`, áp dụng *State-Gated Tool Filtering* & *Stage-Aware Prompting* để đảm bảo gọi đủ bằng chứng trước khi lập đề xuất, đồng thời giữ *Luồng mẫu offline*.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không fallback im lặng sang mẫu giả khi Cloudflare AI lỗi; trả lỗi rõ ràng để tiếp tục từ checkpoint.

**Qua mốc:** Chạy live thành công cả 5 kịch bản thật với Cloudflare Workers AI (`TK-1001`..`TK-1004` và chặn lệnh cấm `run_shell`). Commit dự kiến: `feat(task-agent): complete m1`.

### M2 — Kho đơn hàng SQLite (`orders`), 8 công cụ & Chốt chặn tài chính cứng
**Trạng thái:** completed — Bổ sung migration `0002_orders.py`, công cụ thứ 8 `lookup_order`, Gói hành động đa chiều (`approve_refund`, `issue_voucher`, `escalate_incident`, `reply_only`), quy định hoàn tiền 7 ngày/SLA (`refund-v1`, `sla-v1`), bộ lọc Prompt Injection và khóa trần hoàn tiền cứng theo giá trị đơn thật trong DB.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi tool bị khóa chặt bởi `TOOL_MODELS` và Pydantic `strict=True`; mọi hành vi ép hoàn tiền vượt giá trị đơn hoặc quá hạn đều bị chặn tại tầng Python policy.

**Qua mốc:** `test_refund_fraud_amount_is_hard_blocked_by_policy` xanh; `TK-1001` hoàn đúng `1.200.000đ`, `TK-1002` đổi sang voucher 15%, `TK-1004` bật 5 cảnh báo đỏ và chặn hoàn 5 triệu. Commit dự kiến: `feat(task-agent): complete m2`.

### M3 — Tạo Ticket tự do, Duyệt sửa song song & Cập nhật nguyên tử `tickets + orders`
**Trạng thái:** completed — Gỡ cookie phiên ẩn danh sang `local-workspace`, thêm `POST /api/tickets` (nhận tin nhắn tự do kèm `order_id`), `POST /api/workspace/reset`, duyệt sửa song song (`edited_reply` + `edited_note`), cập nhật nguyên tử đồng thời `tickets + orders + actions` trong cùng transaction `BEGIN IMMEDIATE` và xuất biên bản Markdown.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Vẫn giữ toàn vẹn kiểm tra SHA-256 của đề xuất gốc, ticket revision và sức chứa đội tại thời điểm commit.

**Qua mốc:** `test_edit_and_approve_preserves_audit_trail`, `test_local_workspace_create_ticket_and_reset` và export Markdown xanh 100%. Commit dự kiến: `feat(task-agent): complete m3`.

### M4 — Thiết kế lại Giao diện Vue 3 với Kho đơn hàng & Action Hero Banner
**Trạng thái:** completed — Làm mới toàn bộ giao diện Slate + Indigo: Popover trạng thái Cloudflare AI + LangGraph (8 công cụ), bảng kho đơn hàng DB & thanh tải 3 đội ở cột trái, modal **+ Tạo ticket mới** tự do, Action Hero Banner nổi bật hành động tài chính, 2 ô sửa song song Tin nhắn khách + Ghi chú nội bộ và tải Biên bản (`.md`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tự động cập nhật trạng thái đơn hàng ở cột trái ngay sau khi bấm Phê duyệt.

**Qua mốc:** `11/11` Vitest và `vue-tsc --noEmit && vite build` xanh hoàn toàn. Commit dự kiến: `feat(task-agent): complete m4`.

### M5 — Kiểm thử tự động toàn luồng & Smoke Test Live Cloudflare AI
**Trạng thái:** completed — Nâng cấp bộ kiểm thử lên `28/28` pytest (bao phủ 8 tool, chặn gian lận hoàn tiền, Cloudflare MockTransport, duyệt sửa song song, cập nhật nguyên tử `tickets + orders`, Injection guardrail, concurrent apply, crash recovery), `11/11` Vitest, `scripts/evaluate.py` (5/5 ca) và live smoke test 5/5 với Cloudflare Workers AI thật.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi luồng nghiệp vụ, tài chính và bảo mật trọng yếu đều được xác minh tự động.

**Qua mốc:** `ruff`, `28/28` pytest, `11/11` Vitest, `vite build`, `evaluate.py` và live smoke test 5/5 Cloudflare AI đều xanh 100%. Commit dự kiến: `feat(task-agent): complete m5`.

### M6 — Bộ benchmark xử lý đơn hàng & Red-team Prompt Injection doanh nghiệp thật
**Trạng thái:** in_progress — Chờ tập khiếu nại & đơn hàng thực tế đa dạng (tối thiểu 100 ca vận hành kèm 30 kịch bản tấn công Prompt Injection tinh vi) để đo độ chính xác chọn hành động hoàn tiền/voucher, tỷ lệ tự chặn và chi phí/độ trễ trung bình của Cloudflare Workers AI.

- Xây dựng bộ đánh giá tự động đo độ chính xác chọn đội, chọn hành động tài chính và tỷ lệ chống gian lận 100%.

**Qua mốc:** Độ chính xác chọn đúng hành động & đội >= 95%, tỷ lệ vượt qua bài test red-team Prompt Injection đạt 100% và thời gian chạy mỗi ticket < 6 giây. Commit dự kiến: `feat(task-agent): complete m6`.

### M7 — Đồng bộ tài liệu, sơ đồ kiến trúc và bản đồ code lên App học (Hoàn thiện 10/10 Repo)
**Trạng thái:** completed — Cập nhật đầy đủ README, kiến trúc, hợp đồng API, kế hoạch triển khai, báo cáo triển khai, sơ đồ Mermaid và bản đồ code (`project-code-map.json`) của bản nâng cấp Order Support & Refund/Action Agent lên ứng dụng học tập.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Hoàn thiện 10/10 dự án có đủ 5 tab Blueprint tương tác trên ứng dụng học tập AI Path.

**Qua mốc:** Toàn bộ test và build của `learning-app` xanh 100%. Commit dự kiến: `feat(task-agent): complete m7`.
