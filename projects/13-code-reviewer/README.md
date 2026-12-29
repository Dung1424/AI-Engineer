# Mây Guard — AI Code Reviewer, Security Auditor & MCP Server (Repo 13)

Hệ thống kiểm định mã nguồn và rà soát bảo mật đa ngôn ngữ theo kiến trúc lai **4 tầng**, hỗ trợ cả **tải lên nguyên Repo** (chọn thư mục, kéo thả `.zip`, dán link GitHub, quét thư mục máy), **dán code/diff nhanh**, **CLI chặn CI/CD** và **MCP Server JSON-RPC 2.0**.

## Điểm nổi bật
- **Hỗ trợ 33+ định dạng tệp & đa hệ sinh thái:** Python (FastAPI/Django/Flask), TypeScript/JavaScript (React/Next.js/NestJS/Vue 3/Svelte/Astro), PHP/Laravel, Go, Java/Spring, C#/.NET, Kotlin/Android, Swift/iOS, Flutter/Dart, Rust, Ruby/Rails, C/C++, SQL, GraphQL, Protobuf, Terraform, Docker.
- **Chọn đúng phần cần quét (Smart Scope & `showDirectoryPicker`):** đọc trực tiếp thư mục dự án trên Chrome/Edge qua File System Access API và bỏ qua ngay `node_modules`, `vendor`, `.venv`, `.git`, `.output`, `.next`, `.nuxt`, `public/`, `assets/`, `tests/`, `migrations/`, file nén 1 dòng (minified) trước khi đếm tệp (không dính popup xác nhận hàng trăm nghìn file); hỗ trợ tick từng thư mục con và đóng gói JSON Bundle quét mượt **>1.000 file**.
- **Tầng 1 — Diff & AST Blast Radius ($O(N)$):** tách chính xác số dòng thực và dò hàm/class cùng danh sách `callers` chéo file ngay trong RAM lẫn trên đĩa.
- **Tầng 2 — Quét tĩnh đa ngôn ngữ (0 AI) + Quét CVE thư viện qua OSV.dev:**
  - 16 nhóm luật bảo mật & độ tin cậy đa ngôn ngữ + Python AST phân tích lỗi trải nhiều dòng (SQLi, Secret/Private Key, Command Injection, RCE/Deserialization/Buffer, XSS/Blade/WebView, SSL/TLS Bypass, CORS `*`, MD5/SHA-1, Missing Timeout, Bare Except, Mutable Default `[]/{}`, Infra `privileged`/`0.0.0.0/0`).
  - Tự động đọc 8 loại file manifest (`package.json`, `composer.json`, `requirements.txt`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pubspec.yaml`, `*.csproj`) và tra **OSV.dev API** (`querybatch` + `vulns/{id}`, miễn phí, không cần API key) để báo **mã CVE/GHSA** kèm phiên bản đã vá (`DEP-CVE`).
- **Tầng 3 — Model Routing (`Qwen2.5-Coder 32B` + `Llama 3.3 70B`) & Zero-Nitpick Prompt:** tự xếp hạng file rủi ro cao, chia tối đa **4 lô song song** (tới 18 file trọng yếu) gửi **`@cf/qwen/qwen2.5-coder-32b-instruct`** chuyên sâu soi lỗi IDOR/Race Condition/logic (cấm báo vặt `Zero-Nitpick`), và dùng **`@cf/meta/llama-3.3-70b-instruct-fp8-fast`** viết nhanh Tổng quan kiến trúc + 3 ưu tiên sửa trước (tự fallback mượt khi tắt AI hoặc mất mạng).
- **Tầng 4 — Grounding Verifier & Merge Gate:** đối chiếu 100% đường dẫn & số dòng thực, loại bỏ lỗi ảo (`dropped_hallucinations`), gộp lỗi trùng, chấm điểm `0–100` và chốt `BLOCK` / `COMMENT` / `APPROVE`.

## Cách chạy nhanh
```bash
cd projects/13-code-reviewer
python3 scripts/dev.py
```
- **Web Studio (Vue 3 · giao diện sáng 3 tab):** http://127.0.0.1:5187/
- **FastAPI REST API:** http://127.0.0.1:8023/docs

## Kiểm thử, CLI & MCP Server
```bash
# Chạy toàn bộ 12 unit & integration tests (gồm OSV.dev, >1.000 file, Laravel, Polyglot, JS precision)
backend/.venv/bin/pytest backend/tests -v

# Chạy Golden Benchmark 6 PR chuẩn (Precision / Recall / F1)
backend/.venv/bin/code-reviewer benchmark

# Chạy CLI chặn CI/CD (exit code 1 nếu BLOCK, 0 nếu APPROVE)
backend/.venv/bin/code-reviewer review --sample pr-01-sqli-secret --no-ai

# Chạy MCP Server (JSON-RPC 2.0 stdio cho IDE / AI Agent)
backend/.venv/bin/python -m code_reviewer.mcp_server

# Kiểm thử & build Frontend Vue 3
npm --prefix frontend test && npm --prefix frontend run build
```
