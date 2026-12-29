# Kế hoạch Mây Guard — Repo 13
Bản chỉnh sau review: 1
Trạng thái: **Bản AI Code Reviewer, PR Security Auditor & MCP Server hoàn chỉnh 4 tầng (T1 Diff & AST Blast Radius → T2 Quét tĩnh 0 AI → T3 Cloudflare AI Llama 3.3 70B + Heuristic Offline → T4 Grounding Verifier chống bịa số dòng & Cổng Merge Gate) đã triển khai M0–M5 kèm CLI, MCP Server (stdio JSON-RPC 2.0), 6 PR Golden Benchmark (Precision/Recall/F1 = 1.00) và Vue 3 Web Studio**

## 1. Đích đến của bản đầu tiên
Mây Guard là hệ thống **AI Code Reviewer & PR Security Auditor** chạy chuẩn thực chiến cho lập trình viên cá nhân và đội ngũ kỹ thuật: đọc trực tiếp **Unified Git Diff**, **Git repo local (`working` / `staged` / `last_commit`)** hoặc **6 Pull Request mẫu Golden Benchmark**, chạy pipeline 4 tầng tách bạch giữa tầng xác định (Diff/AST + Quét tĩnh `0 AI`) và tầng AI sâu (`Llama 3.3 70B` qua Cloudflare Workers AI kèm chế độ Heuristic Offline), hậu kiểm 100% số dòng bằng **Grounding Verifier** để lọc bỏ hoàn toàn lỗi ảo, quyết định cổng merge (`BLOCK` / `COMMENT` / `APPROVE`) và cung cấp đồng thời 3 giao diện: **Vue 3 Web Studio (`5187`)**, **CLI (`code-reviewer`)** trả exit code `1` khi `BLOCK` để chặn CI/CD, và **MCP Server (`code_reviewer.mcp_server`)** để IDE/AI Agent gọi trực tiếp.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Pipeline 4 tầng đầy đủ: Unified Diff Parser + Python AST Blast Radius (`callers`), Bộ quét tĩnh xác định `0 AI` (SQLi, Hardcoded Secret, Command Injection/eval, Bare Except, Missing Timeout, Vue `v-html` XSS), Tầng 3 LLM Review (`Llama 3.3 70B` + Heuristic N+1/Logic fallback), Tầng 4 Grounding Verifier & Auto-Dedupe + Merge Gate | Tích hợp GitHub App Webhook tự đăng inline comment lên PR thực trên GitHub Cloud |
| 3 bề mặt sử dụng thật: FastAPI + Vue 3 Web Studio (`8023`/`5187`), CLI (`code-reviewer review --staged/--repo/--sample`, `code-reviewer benchmark`) trả exit code `1` khi `BLOCK`, và MCP Server JSON-RPC 2.0 (`review_git_diff`, `audit_security`) | Phân tích đồ thị lời gọi đa ngôn ngữ (TypeScript/Go/Rust) bằng Tree-sitter và lưu lịch sử trên PostgreSQL phân tán |
| Bộ 6 PR Golden Benchmark tích hợp sẵn (4 PR lỗi thực chiến + 2 PR sạch chống cảnh báo giả) chấm tự động Precision / Recall / F1 và số lỗi ảo đã lọc | Tùy biến bộ luật nội bộ theo tệp `.mayguard.yml` trên từng kho mã nguồn |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Pipeline 4 tầng dùng thật qua Web, CLI & MCP | Unified Diff Parser, Python AST Blast Radius, Static Scanner 0 AI (6 nhóm luật), LlmCodeReviewer (Cloudflare Llama 3.3 70B + Heuristic Offline), Grounding Verifier chống lỗi ảo, SQLite ReviewStore, FastAPI (8023), CLI (exit code 1 khi BLOCK), MCP Server JSON-RPC 2.0 và Vue 3 Web Studio (5187) | GitHub App Webhook tự đăng inline comment trên GitHub Cloud và Tree-sitter AST đa ngôn ngữ |
| Kiểm chứng & bàn giao | Toàn bộ `pytest` (4/4 gồm Grounding Verifier, Golden Benchmark 6/6 đạt F1=1.00, API CRUD và MCP JSON-RPC), CLI exit code (`BLOCK=1`, `APPROVE=0`), Vitest + `vue-tsc && vite build`, smoke test sống `python3 scripts/dev.py` | Benchmarking thêm trên các PR mã nguồn mở cỡ lớn (>50 file/PR) |

### Một hành trình để nghiệm thu
1. Chạy `python3 scripts/dev.py` để tự khởi tạo SQLite và bật đồng thời FastAPI (`8023`) + Vue 3 Web Studio (`5187`), rồi mở `http://127.0.0.1:5187/`.
2. Chọn PR mẫu `#101` (SQLi + Lộ API Key) để quan sát Merge Gate `CHẶN MERGE`, thanh telemetry 4 tầng và Unified Diff Viewer gạch đỏ đúng dòng vi phạm kèm gợi ý Patch.
3. Chọn PR mẫu `#105` / `#106` (PR sạch) để xác nhận `100/100 ĐẠT CHUẨN` với 0 cảnh báo giả.
4. Bấm `Chạy Golden Benchmark (6 PR)` và kiểm tra `6/6 đạt · Precision 100% · Recall 100% · F1 100%`.
5. Thử dán Unified Diff tùy chỉnh hoặc quét một Git repo trên máy, sao chép GitHub PR Markdown 1 chạm và chạy thử CLI `code-reviewer review --sample pr-01-sqli-secret --no-ai`.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Web Studio (5187) / CLI / MCP Server"] --> API["FastAPI REST API (8023) & CodeReviewerService"]
  API --> T1["Tầng 1: Unified Diff Parser + Python AST Blast Radius"]
  T1 --> T2["Tầng 2: Static Security Scanner (0 AI · SQLi/Secret/RCE/XSS)"]
  T1 --> T3["Tầng 3: Cloudflare AI Llama 3.3 70B / Heuristic N+1 Reviewer"]
  T2 --> T4["Tầng 4: Grounding Verifier & Auto-Dedupe (Chống bịa số dòng)"]
  T3 --> T4
  T4 --> GATE["Merge Gate (BLOCK / COMMENT / APPROVE) + GitHub PR Markdown"]
  GATE --> DB[("SQLite ReviewStore: reviews history")]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue 3 Web Studio | Trạm review PR 2 cột: chọn 6 PR mẫu, dán Unified Diff hoặc quét Git repo local, xem Điểm sức khỏe PR, thanh đo độ trễ 4 tầng, AST Blast Radius, lọc lỗi theo mức độ, Diff Viewer có chú thích lỗi từng dòng, chạy Golden Benchmark và copy Markdown | Không chạy phân tích bảo mật trên trình duyệt; luôn gọi qua REST API FastAPI |
| API, CLI & MCP | Khai báo REST (`/api/health/ready`, `/samples`, `/reviews`, `/markdown`, `/benchmark/run`), CLI (`code-reviewer review/benchmark`) và MCP Server JSON-RPC 2.0 (`review_git_diff`, `audit_security`) | Không chứa luật quét hay logic chấm điểm trực tiếp; ủy thác hoàn toàn cho `CodeReviewerService` |
| Pipeline Service | `CodeReviewerService` điều phối tuần tự 4 tầng, đo độ trễ từng tầng (`t1`–`t4`), chạy `run_golden_benchmark` tính Precision/Recall/F1 và kết xuất Markdown PR comment | Thuần điều phối luồng, không gọi trực tiếp SQLite mà qua `ReviewStore` |
| Domain Engines | `diff_parser.py` tách hunk/số dòng thật, `ast_analyzer.py` tìm hàm/class & callers, `static_scanner.py` quét 0 AI, `verifier.py` xác minh dòng tồn tại & gộp trùng, `samples.py` chứa 6 PR Golden Benchmark | Thuần Python xác định, 0 phụ thuộc mạng hay DB, kiểm thử đơn vị độc lập |
| LLM & OSV.dev CVE Auditor | `llm_reviewer.py` chạy Multi-Batch Cloudflare AI (`Llama 3.3 70B`, 4 lô song song + RepoOverview + Heuristic offline); `dependency_auditor.py` đọc 8 loại manifest và tra CVE thật tự động qua API mở OSV.dev | Không tự quyết định Merge Gate; mọi phát hiện bắt buộc đi qua Tầng 4 Grounding Verifier và không gửi code nội bộ sang OSV.dev |
| SQLite Store | `ReviewStore` lưu lịch sử review, tải lại toàn bộ báo cáo JSON, xóa lẻ hoặc xóa sạch lịch sử | Chỉ chịu trách nhiệm lưu trữ bền vững, không chứa logic review |

## 3. Các mốc
### M0 — Khung dự án, Pydantic Models & SQLite ReviewStore
**Trạng thái:** completed — Khởi tạo `projects/13-code-reviewer`, Python 3.12 venv (`fastapi`, `uvicorn`, `httpx`, `pydantic`, `pytest`), lược đồ Pydantic cho Diff/AST/Finding/Timings/Report/Benchmark và `ReviewStore` SQLite.

**Qua mốc:** `code-reviewer init-db` và `GET /api/health/ready` trả `200 OK`.

### M1 — Tầng 1 (Unified Diff Parser + AST Blast Radius) & Tầng 2 (Static Scanner 0 AI)
**Trạng thái:** completed — Tách chính xác hunk và số dòng mới từ unified diff; phân tích Python AST tìm symbol bị sửa & danh sách callers; xây bộ quét tĩnh xác định `0 AI` cho SQLi, Hardcoded Secret, Command Injection/eval, Bare Except, Missing Timeout và Vue `v-html` XSS.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** Phát hiện 100% lỗ hổng xác định trong <2ms không tốn token AI.

### M2 — Tầng 3 (Cloudflare Llama 3.3 70B + Heuristic Fallback) & Tầng 4 (Grounding Verifier)
**Trạng thái:** completed — Tích hợp `LlmCodeReviewer` gọi Cloudflare Workers AI `Llama 3.3 70B` có fallback Heuristic N+1/logic, kết hợp `verify_and_deduplicate` loại bỏ 100% phát hiện sai đường dẫn hoặc sai số dòng diff, gộp lỗi trùng và chấm điểm Merge Gate (`BLOCK` / `COMMENT` / `APPROVE`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `test_grounding_verifier_drops_hallucinations` và 6/6 Golden Benchmark đạt `Precision=1.00`, `Recall=1.00`, `F1=1.00`.

### M3 — FastAPI REST API, CLI CI/CD & MCP Server JSON-RPC 2.0
**Trạng thái:** completed — Hoàn thiện REST API quản lý review/benchmark/export Markdown, CLI `code-reviewer review` trả mã thoát `1` khi `BLOCK` (`0` khi `APPROVE`) và MCP Server stdio (`review_git_diff`, `audit_security`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `4/4` pytest (API, Grounding Verifier, Golden Benchmark, MCP JSON-RPC) và kiểm thử CLI exit code xanh 100%.

### M4 — Vue 3 + TypeScript Web Studio (5187)
**Trạng thái:** completed — Xây dựng Web Studio nền tối trên cổng `5187` gồm 6 PR mẫu, dán Unified Diff, quét Git repo local, lịch sử SQLite xóa lẻ/xóa hết, telemetry 4 tầng, AST Blast Radius, Unified Diff Viewer kèm chú thích lỗi từng dòng, bảng Golden Benchmark và sao chép GitHub PR Markdown.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** Vitest (`src/App.test.ts`) và `vue-tsc --noEmit && vite build` xanh 100%.

### M5 — Đánh giá Golden Benchmark 6 PR & Kiểm thử End-to-End
**Trạng thái:** completed — Chạy tự động bộ 6 PR chuẩn (4 PR lỗi thực chiến + 2 PR sạch) đo Precision / Recall / F1 đạt `1.00 / 1.00 / 1.00` và kiểm thử sống `python3 scripts/dev.py` trên cổng `8023` + `5187`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `code-reviewer benchmark` đạt `6/6`, API `/api/health/ready` và Web Studio `5187` cùng phản hồi `200 OK`.

### M6 — Mở rộng GitHub App Webhook & Tree-sitter AST đa ngôn ngữ (Mở cho giai đoạn sau)
**Trạng thái:** planned — Tích hợp GitHub App Webhook tự đăng inline review comment lên Pull Request thực trên GitHub Cloud và mở rộng phân tích đồ thị kiểu tĩnh đa ngôn ngữ bằng Tree-sitter.

**Qua mốc:** Webhook nhận sự kiện `pull_request` và tự đăng nhận xét đã qua Grounding Verifier.

### M7 — Nâng cấp Đa ngôn ngữ (33+ Tech), Smart Scope (>1.000 file), OSV.dev CVE & Đồng bộ AI Path
**Trạng thái:** completed — Mở rộng 33+ định dạng ngôn ngữ (Python, PHP/Laravel, JS/TS/React/Vue/Svelte, Go, Java/Spring, C#/.NET, Kotlin/Android, Swift/iOS, Flutter/Dart, Rust, C/C++, Terraform, Docker), thêm Smart Scope bỏ `public/test/minified`, JSON Bundle vượt trần 1.000 file, **Dependency CVE Audit tự động qua OSV.dev**, Multi-Batch Llama 3.3 70B (4 lô song song), giao diện sáng Mây Studio 3 tab và đồng bộ trọn vẹn lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

**Qua mốc:** `11/11` pytest Backend, `6/6` Golden Benchmark (`F1=1.00`), kiểm chứng sống OSV.dev API và toàn bộ test suite + build của `learning-app` xanh 100%.
