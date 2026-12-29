# Kiến trúc Mây Guard — AI Code Reviewer, Security Auditor & MCP Server

```mermaid
flowchart TD
  UI["Vue 3 Web Studio (5187) · CLI (CI Exit Code) · MCP Server (JSON-RPC 2.0)"] --> API["FastAPI REST API (8023) · JSON Bundle (>1000 files) & Upload"]
  API --> LOADER["Smart Scope Loader (33+ đuôi file, bỏ public/test/minified, 8 Manifest)"]
  LOADER --> T1["Tầng 1: Diff Parser + AST Blast Radius O(N) (Callers RAM & Đĩa)"]
  T1 --> T2["Tầng 2 (0 AI): 16 Luật Đa Ngôn Ngữ + Python AST + OSV.dev CVE Audit"]
  T1 --> T3["Tầng 3: Multi-Batch Cloudflare Llama 3.3 70B (4 lô song song) + Heuristic"]
  T2 --> T4["Tầng 4: Grounding Verifier (Lọc 100% lỗi ảo) & Auto-Dedupe"]
  T3 --> T4
  T4 --> OUT["Merge Gate (BLOCK/COMMENT/APPROVE) + Repo Overview + GitHub PR Markdown"]
  OUT --> DB[("SQLite ReviewStore + 6 PR Golden Benchmark")]
```

## Tách bạch trách nhiệm các lớp
- **Ingestion & Smart Scope (`domain/repo_loader.py`):** nạp từ thư mục upload (JSON bundle vượt trần multipart 1.000 file), `.zip` (chống Zip-Slip, tối đa 100 MB), link GitHub (`--depth 1` tạm thời tự dọn), thư mục máy (`/api/repo/preview`) hoặc dán code thuần; lọc theo `production_code` / `security_critical` / `all_code` và tự loại file nén 1 dòng (minified).
- **Tầng 1 (`domain/diff_parser.py`, `domain/ast_analyzer.py`):** ánh xạ chính xác số dòng thực của 33+ định dạng ngôn ngữ; dựng chỉ mục ngược $O(N)$ để tìm callers chéo file cả trên đĩa lẫn trong RAM.
- **Tầng 2 (`domain/static_scanner.py`, `providers/dependency_auditor.py`):** 16 luật tĩnh chính xác cao cho Python, JS/TS, React/Vue/Svelte, PHP/Laravel, Go, Java/Spring, C#/.NET, Kotlin/Android, Swift/iOS, Flutter/Dart, C/C++, Docker/Terraform + Python AST kiểm lỗi nhiều dòng + tra CVE thư viện thật tự động qua **OSV.dev** (`querybatch` + `vulns/{id}`).
- **Tầng 3 (`providers/llm_reviewer.py`):** xếp hạng ưu tiên file nghiệp vụ, chia tối đa 4 lô song song (`ThreadPoolExecutor`) gửi `Llama 3.3 70B` (Cloudflare Workers AI) và tạo `RepoOverview` (Tech stack, tóm tắt kiến trúc & 3 ưu tiên sửa trước).
- **Tầng 4 (`domain/verifier.py`, `services/reviewer.py`, `repositories/store.py`):** kiểm chứng 100% `(file, line)` tồn tại thật, khử trùng lặp, chấm điểm `0–100`, lưu SQLite và xuất báo cáo Markdown.
