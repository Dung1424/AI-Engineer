# Kiến trúc repo 10

Ứng dụng gồm giao diện Vue 3, FastAPI backend, bộ điều phối LangGraph (`StateGraph` + `SqliteSaver`), trợ lý Tool-Calling Cloudflare Workers AI và hai tệp SQLite cục bộ (`tasks.sqlite3` & `checkpoints.sqlite3`). Backend kiểm soát toàn bộ quyền thực thi; LLM tuyệt đối không có quyền tự ghi DB.

## Các lớp

| Lớp | File chính | Trách nhiệm |
| --- | --- | --- |
| Vue/composables | `frontend/src/App.vue`, `composables/useWorkspace.ts`, `components/*` | Hộp ticket tự do, bảng đơn hàng DB, thanh tải 3 đội, dòng thời gian tool, duyệt sửa song song tin nhắn khách + ghi chú và xuất biên bản |
| API & Middleware | `api/routes.py`, `api/middleware.py` | Endpoint REST trong `local-workspace`, kiểm Origin/Host, giới hạn body và xuất Markdown/JSON |
| Service & Jobs | `services/workspace.py`, `services/jobs.py` | Tạo ticket tự do, reset workspace, tạo/duyệt/retry run và chạy 1 worker LangGraph với `SqliteSaver` |
| LangGraph Engine | `services/graph.py` | Vòng `plan → tools → review (interrupt) → apply`, kiểm allowlist 8 công cụ (gồm `lookup_order`), đệm sự kiện chống lặp |
| Domain & Security Policy | `domain/schemas.py`, `domain/policy.py`, `domain/fixtures.py` | 8 schema tool, 4 quy định sổ tay (`routing/priority/refund/sla`), quét Prompt Injection và chốt chặn hoàn tiền cứng theo DB |
| Planner Provider | `providers/planner.py` | `CloudflarePlanner` (State-Gated Tool-Calling + Stage-Aware Prompting) và `DemoPlanner` (offline) |
| SQLite Store | `repositories/store.py`, `repositories/models.py` | Transaction `BEGIN IMMEDIATE`, idempotency, SHA-256 đề xuất, cập nhật đồng bộ `tickets` + `orders` + `actions` trong 1 commit |

```mermaid
flowchart TD
  UI["Vue 3 Agent Workstation (Launcher + Proposal Edit + Trace + Capacity)"] --> API["FastAPI REST API & local-workspace"]
  API --> WS["WorkspaceService (CreateTicket / Start / Decide / Retry / Reset)"]
  WS --> Jobs["JobManager (1-Worker Queue & SqliteSaver Resume)"]
  Jobs --> Graph["LangGraph StateGraph (plan -> tools -> review interrupt -> apply)"]
  Graph --> Planner["CloudflarePlanner (Live Tool-Calling) / DemoPlanner (Offline)"]
  Graph --> Policy["Policy & Financial Guardrail (8 Tools + Refund Cap + Injection Scan)"]
  Graph --> Store["SQLite Store (tickets / orders / runs / events / actions)"]
  Graph --> CP["SqliteSaver Checkpoint (checkpoints.sqlite3)"]
  WS --> Store
  API --> Exp["Audit Report Exporter (Markdown / JSON)"]
```

## Vòng chọn tool, lớp chống Prompt Injection & chốt chặn tài chính

- Tối đa **12 lượt chọn tool** (`MAX_STEPS = 12`, `ENGINE = ticket-graph-v3`).
- Chỉ **8 công cụ trong `TOOL_MODELS`** được phép chạy: `get_ticket`, `lookup_order`, `search_handbook`, `get_team_capacity`, `check_sla_policy`, `list_recent_tickets`, `propose_assignment`, `stop_without_action`. Mọi tên tool lạ (`run_shell`, `send_email`...) hoặc tham số sai Pydantic `strict=True` đều bị chặn ngay.
- **State-Gated Tool Filtering & Stage-Aware Prompting**: ở lượt đọc dữ liệu, model chỉ thấy nhóm tool thu thập bằng chứng; khi đủ bằng chứng (`ticket + order + handbook + capacity + sla`) mới mở `propose_assignment` để đảm bảo 100% quyết định có căn cứ thực.
- **Chốt chặn tài chính cứng (`domain/policy.py`)**: dù LLM có bị Prompt Injection đánh lừa đề xuất hoàn 5.000.000đ cho đơn 150.000đ hay hoàn tiền đơn quá hạn 7 ngày, tầng Python policy vẫn bác bỏ đề xuất trước khi hiện lên màn hình duyệt.

## Duyệt có chỉnh sửa song song & Ghi nguyên tử `tickets + orders`

1. `propose_assignment` băm SHA-256 đề xuất chuẩn hóa (gồm cả `action_type`, `order_id`, `refund_amount_vnd`, `customer_reply`, `draft_note`, `sla_target`, `security_flags`), lưu vào bảng `runs`, rồi dừng tại node `review` bằng `interrupt()`.
2. Khi quản lý duyệt (`POST /api/runs/{id}/decision`), họ có thể chỉnh sửa cả **Tin nhắn gửi khách (`edited_reply`)** lẫn **Ghi chú nội bộ (`edited_note`)**.
3. Trong node `apply`, transaction `BEGIN IMMEDIATE` kiểm lại `decision == "approve"`, khớp `proposal_hash`, `ticket.revision` và sức chứa đội, rồi cập nhật đồng thời **cả bảng `tickets`, bảng `orders` (`refunded` / `voucher_issued` / `escalated`) và biên nhận `actions`** trong cùng một commit.
