# Tài liệu API, CLI & MCP — Mây Guard (Repo 13)

Backend chạy bằng FastAPI ở cổng `8023` (`http://127.0.0.1:8023/docs`), dùng chung duy nhất `CodeReviewerService` và SQLite (`backend/runtime/code_reviewer.sqlite3`) cho cả Web Studio (`5187`), CLI CI/CD và MCP Server.

## 1. REST API (FastAPI · cổng 8023)

| Method | Endpoint | Chức năng |
| --- | --- | --- |
| `GET` | `/api/health` | Kiểm tra trạng thái máy chủ, phiên bản model Cloudflare AI (`cf_code_model`, `cf_overview_model`), trạng thái `cloudflare_ai_ready` và cấu hình OSV.dev. |
| `GET` | `/api/samples` | Lấy danh sách 6 Pull Request mẫu dùng cho thử nhanh và Golden Benchmark. |
| `POST` | `/api/repo/preview` | Quét nhanh cấu trúc thư mục con trên đĩa hoặc thư mục tải lên để hiển thị checkbox chọn phạm vi (`include_dirs`). |
| `POST` | `/api/reviews` | Chạy kiểm định 4 tầng từ PR mẫu, đoạn code/diff dán tay, đường dẫn thư mục máy (`source_type=local_repo`), Git working/staged/last_commit hoặc link GitHub (`source_type=github_url`). |
| `POST` | `/api/reviews/upload` | Tải lên tệp `.zip` (tối đa 100 MB, chống Zip-Slip) hoặc multipart nhiều tệp (`max_files=10000`) kèm tham số `scope` (`production_code` / `security_critical` / `all_code`), `include_dirs` và `use_ai`. |
| `POST` | `/api/reviews/upload-bundle` | Nhận gói JSON chứa danh sách `{path, content}` do trình duyệt đọc trực tiếp từ `window.showDirectoryPicker()` (đã loại sẵn `node_modules`, `.git`, `.output`), vượt trần multipart khi quét mượt **>1.000 file**. |
| `GET` | `/api/reviews` | Danh sách lịch sử các lần kiểm định gần nhất lưu trong SQLite. |
| `GET` | `/api/reviews/{review_id}` | Chi tiết một báo cáo kiểm định: điểm sức khỏe `0–100`, quyết định Merge Gate (`BLOCK`/`COMMENT`/`APPROVE`), độ trễ từng tầng T1–T4, `repo_overview`, `tech_stack`, `findings` (gồm cả `DEP-CVE` từ OSV.dev), `blast_radius` và `files`. |
| `GET` | `/api/reviews/{review_id}/markdown` | Xuất báo cáo dạng GitHub Pull Request Review Markdown để dán 1 chạm vào PR. |
| `DELETE` | `/api/reviews/{review_id}` | Xóa một bản ghi kiểm định khỏi lịch sử SQLite. |
| `POST` | `/api/benchmark` | Chạy Golden Benchmark 6 PR chuẩn và trả về `Precision`, `Recall`, `F1` và chi tiết từng ca kiểm thử. |

## 2. Giao diện dòng lệnh (CLI CI/CD)

```bash
# Kiểm định PR mẫu hoặc diff cục bộ (exit code 1 nếu BLOCK, 0 nếu APPROVE)
backend/.venv/bin/code-reviewer review --sample pr-01-sqli-secret --no-ai

# Chạy Golden Benchmark 6 PR chuẩn
backend/.venv/bin/code-reviewer benchmark
```

## 3. MCP Server (JSON-RPC 2.0 qua stdio)

Khởi chạy cho IDE hoặc AI Agent qua lệnh:

```bash
backend/.venv/bin/python -m code_reviewer.mcp_server
```

Các công cụ (`tools/list` · `tools/call`) cung cấp:
- `review_git_diff`: kiểm định toàn bộ pipeline 4 tầng trên đoạn Unified Diff hoặc thay đổi Git cục bộ, trả về danh sách phát hiện đã qua Grounding Verifier và quyết định Merge Gate.
- `audit_security`: quét nhanh Tầng 2 (16 nhóm luật bảo mật tĩnh 0 AI + Python AST nhiều dòng + OSV.dev CVE khi có manifest) cho một đoạn mã hoặc thư mục dự án.
