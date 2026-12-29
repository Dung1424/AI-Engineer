# API — Mây Research (Anthropic Orchestrator–Worker · Cổng 8024)

| Method | Endpoint | Mô tả |
| --- | --- | --- |
| `GET` | `/api/health` | Kiểm tra trạng thái máy chủ, cấu hình Model Routing (`lead_model`, `worker_model`) và `max_subagents`. |
| `GET` | `/api/prompts` | Lấy 4 câu hỏi gợi ý đa lĩnh vực (chỉ là đề bài khởi tạo, không có câu trả lời cứng). |
| `POST` | `/api/runs` | Khởi tạo phiên mới bất đồng bộ: Lead Orchestrator chạy Effort Scaling và dừng ở `awaiting_approval` (nếu `require_plan_approval=true`) hoặc chạy thẳng tới hoàn tất. |
| `POST` | `/api/runs/sync` | Khởi tạo & chạy đồng bộ (phục vụ CLI & kiểm thử). |
| `POST` | `/api/runs/{run_id}/approve-plan` | Duyệt (hoặc chỉnh sửa/thêm/xóa) danh sách Subagent từ cổng HITL và thả chạy song song trên luồng nền. |
| `POST` | `/api/runs/{run_id}/approve-plan/sync` | Duyệt kế hoạch & chạy đồng bộ tới hoàn tất. |
| `GET` | `/api/runs` | Danh sách lịch sử các phiên nghiên cứu gần đây từ SQLite. |
| `GET` | `/api/runs/{run_id}` | Chi tiết toàn bộ `RunRecord` (plan, tasks, subagent_briefs, sources, report V1/V2, citation verdict, metrics). |
| `GET` | `/api/runs/{run_id}/stream` | Luồng SSE thời gian thực (`plan_ready`, `task_status`, `subagent_compressed`, `followup_spawned`, `citation_verdict`, `run_completed`). |
| `GET` | `/api/runs/{run_id}/markdown` | Xuất báo cáo Deep Research dạng Markdown (`text/plain`). |
| `POST` | `/api/runs/{run_id}/cancel` | Yêu cầu dừng an toàn phiên đang chạy. |
| `DELETE` | `/api/runs/{run_id}` | Xóa phiên khỏi SQLite. |
| `POST` | `/api/eval` | Chạy bộ 4 bài kiểm chuẩn Golden Eval (`Effort Scaling`, `HITL + Compression`, `Citation Reflection`, `SSRF Firewall`). |
