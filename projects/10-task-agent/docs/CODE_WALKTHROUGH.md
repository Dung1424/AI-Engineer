# Đọc code theo hành trình một tác vụ

Chạy một tác vụ mẫu rồi lần từ nút trên UI xuống các lớp. Mỗi bước dưới đây có một câu hỏi để kiểm tra bạn đã hiểu đúng trách nhiệm của code.

## 1. Khởi động và ghép dependency

[scripts/dev.py](../scripts/dev.py) kiểm cổng, gọi CLI migration, chạy API, đợi readiness rồi chạy Vite. Script chỉ quản lý các process do nó tạo.

[main.py](../backend/src/task_agent/main.py) ghép Settings → engine/session → Store → JobManager → WorkspaceService. Lifespan kiểm migration, đánh dấu job mồ côi và đóng tài nguyên. [cli.py](../backend/src/task_agent/cli.py) áp dụng migration; [database.py](../backend/src/task_agent/database.py) tạo kết nối và transaction ngắn.

Câu hỏi: tại sao endpoint không tự tạo bảng khi nhận request?

## 2. Từ form đến run

[App.vue](../frontend/src/App.vue) ghép UI. [useWorkspace.ts](../frontend/src/composables/useWorkspace.ts) giữ mục tiêu, ticket, mode, run đang mở và yêu cầu chưa rõ phản hồi. [api.ts](../frontend/src/services/api.ts) gửi JSON với cookie cùng origin, phân biệt lỗi mạng với HTTP 4xx.

Đi theo `start()` → `send()` → `POST /runs` trong [routes.py](../backend/src/task_agent/api/routes.py). [workspace.py](../backend/src/task_agent/services/workspace.py) chọn provider và gửi job. [store.py](../backend/src/task_agent/repositories/store.py) kiểm request key, quota, owner rồi tạo run queued trong transaction.

Pending chỉ được xóa sau ACK hoặc lỗi 4xx đã xác định. GET sau ACK lỗi không làm gửi lại POST. Nếu mất ACK, nút xác nhận dùng nguyên key và payload. Câu hỏi: tại sao tạo UUID mới khi retry có thể nhân đôi công việc?

## 3. Từ job đến LangGraph

[jobs.py](../backend/src/task_agent/services/jobs.py) claim run, mở SqliteSaver và compile graph. Tìm `graph.get_state(config)` để thấy các trường hợp: chưa có checkpoint, đang dừng review, node còn cần chạy tiếp, hoặc graph đã kết thúc cần đồng bộ kết quả.

Run UUID được dùng làm thread ID nội bộ. Resume review dùng `Command(resume=...)`; tiếp tục sau lỗi ở node thường dùng `invoke(None, config)`. Client không được gửi thread ID khác để đọc checkpoint.

## 4. Vòng planner và tool

[graph.py](../backend/src/task_agent/services/graph.py) khai báo AgentState, node và conditional edges:

| Node | Việc thực hiện |
| --- | --- |
| `plan` | Kiểm ngân sách; đọc plan đã lưu hoặc gọi planner; kiểm tên/schema; lưu event |
| `tools` | Chạy tool hoặc dùng lại output đã lưu; chuẩn bị đề xuất nếu đủ dữ liệu |
| `review` | Interrupt; khi resume kiểm hash và quyết định |
| `apply` | Gọi transaction ghi idempotent, tạo outcome từ biên nhận |

[planner.py](../backend/src/task_agent/providers/planner.py) có hai implementation cùng giao diện `next(state, provider)`. DemoPlanner là trình tự/quy tắc cố định, chỉ nhận diện một số cụm ngoài phạm vi. OllamaPlanner gửi lịch sử/tool schemas và nhận đúng một tool call. Văn xuôi “đã xong” không được biến thành bằng chứng thành công.

[schemas.py](../backend/src/task_agent/domain/schemas.py) vừa tạo JSON Schema cho model, vừa kiểm arguments trên backend. Tên có trong prompt nhưng không trong TOOL_MODELS vẫn bị chặn. Trường thừa không cấp thêm quyền.

## 5. Nguồn và chính sách

[fixtures.py](../backend/src/task_agent/domain/fixtures.py) chứa nguồn hư cấu. Search trong graph đối chiếu từ khóa, không phải embedding. [policy.py](../backend/src/task_agent/domain/policy.py) kiểm đã đọc ticket/quy định/tải nhóm, citation có thật, có routing/priority, nhóm và ưu tiên khớp quy tắc.

Snapshot ticket/revision, team và trích quy định đi vào đề xuất. Store chuẩn hóa JSON rồi tạo hash. Ghi chú vẫn cần người dùng đọc; kiểm cấu trúc không chứng minh mọi câu model viết đều đúng.

## 6. Duyệt và biên nhận

[ProposalPanel.vue](../frontend/src/components/ProposalPanel.vue) hiển thị đề xuất đã lưu; chỉ phát quyết định khi người dùng bấm. Backend `decide()` kiểm owner, status, hash và request key rồi lưu quyết định, đặt queued.

Node review chạy lại và nhận quyết định qua interrupt. `Store.apply()` kiểm approval, revision và capacity, cập nhật ticket cùng Action receipt trong một transaction. Primary key run ID giúp đọc lại receipt khi node bị thực thi lại sau commit.

Đọc `require_run`, `decide`, `apply`. Tìm `previous = session.get(Action, run_id)` rồi đọc ca `test_replay_after_commit_before_checkpoint` trong [test_workflow.py](../backend/tests/test_workflow.py).

## 7. UI chỉ báo điều đã quan sát

[TracePanel.vue](../frontend/src/components/TracePanel.vue) ghép event plan/tool theo bước. Không có output thì không đánh dấu đã lưu kết quả. Receipt lấy từ DB, không suy ra từ lời planner.

Polling dùng generation token: đổi run/ticket sẽ vô hiệu phản hồi cũ. UI chuyển tab khi tác vụ chờ duyệt/hoàn tất, không tự gửi quyết định. [useWorkspace.test.ts](../frontend/src/composables/useWorkspace.test.ts) kiểm các tình huống này.

Bài tự kiểm: chỉ ra nơi cần request key, nơi cần transaction, nơi cần checkpoint và nơi cần idempotency. Giải thích vì sao bốn cơ chế này không thay thế nhau.
