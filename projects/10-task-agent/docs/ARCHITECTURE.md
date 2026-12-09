# Kiến trúc repo 10

Ứng dụng gồm Vue frontend, FastAPI backend, LangGraph điều phối và hai SQLite cục bộ. Không có kết nối helpdesk ngoài. Backend là nơi cấp quyền thực thi; model không có quyền tự ghi DB.

## Các lớp

| Lớp | File chính | Trách nhiệm |
| --- | --- | --- |
| HTTP | `api/routes.py`, `middleware.py` | DTO, cookie phiên, origin, body limit, trả trạng thái và export |
| Service | `services/workspace.py` | Tạo run, ghi quyết định, gửi việc cho JobManager |
| Job | `services/jobs.py` | Một worker, claim run, mở checkpoint, invoke/resume, chốt trạng thái |
| Graph | `services/graph.py` | Vòng planner/tool, interrupt review, chuyển sang apply |
| Provider | `providers/planner.py` | Workflow mẫu hoặc Ollama HTTP tool-calling |
| Domain | `domain/schemas.py`, `policy.py` | Schema tool, allowlist, quy định, kiểm nguồn và tạo đề xuất |
| Repository | `repositories/store.py`, `models.py` | Quyền sở hữu, transaction, quota, event cache và biên nhận |
| Startup | `main.py`, `cli.py`, migrations | Wiring, vòng đời ứng dụng, nâng schema |

```mermaid
flowchart TD
  UI["Vue: tạo việc, theo dõi, duyệt"] --> API["FastAPI: phiên và DTO"]
  API --> Service["WorkspaceService"]
  Service --> Store["Store: transaction nghiệp vụ"]
  Store --> DB["tasks.sqlite3"]
  Service --> Jobs["JobManager: một worker"]
  Jobs --> Graph["LangGraph StateGraph"]
  Graph --> Planner["DemoPlanner hoặc OllamaPlanner"]
  Graph --> Store
  Graph --> CP["SqliteSaver: checkpoints.sqlite3"]
```

Frontend tách `services/api.ts` gọi HTTP, `composables/useWorkspace.ts` điều phối màn hình/polling/retry, các component hiển thị trace và đề xuất. UI không tự tính quyền hoặc cập nhật ticket bằng cách sửa state cục bộ rồi giả thành thành công.

## Luồng tạo tác vụ

Client gửi request key, ticket ID, mục tiêu và mode. API xác định owner từ cookie; Store kiểm ticket thuộc phiên, quota và request key. Cùng key/payload trả run trước, khác payload trả 409. Run lưu engine, mục tiêu và cấu hình provider, trạng thái queued.

Worker claim run sang running. `thread_id` chính là run UUID; người dùng không được gửi thread ID khác để truy cập checkpoint. JobManager đọc checkpoint: nếu chưa có state thì khởi tạo; nếu node đang dở thì tiếp tục; nếu đang review mà chưa có quyết định thì giữ chờ; nếu graph đã kết thúc thì đồng bộ kết quả sang DB nghiệp vụ.

## Vòng chọn tool

```mermaid
flowchart TD
  Plan["plan: chọn đúng một tool"] --> Check{"Tên và arguments hợp lệ?"}
  Check -->|Không| Block["Chặn, chưa ghi ticket"]
  Check -->|Có| Tool["tools: chạy hoặc đọc kết quả đã lưu"]
  Tool --> Route{"Kết quả nào?"}
  Route -->|Đọc nguồn| Plan
  Route -->|Đề xuất| Review["review: interrupt"]
  Route -->|Không thể làm| Stop["Dừng không cập nhật"]
```

Tối đa 8 lượt chọn tool, recursion limit 30 cho cả graph. Tool chỉ nhận schema cụ thể; không thực thi hàm theo tên tùy ý. Tool đọc ticket được ràng buộc vào ID của run, không nhận ID từ model. Search là đối chiếu từ khóa trong ba quy định, không phải vector search hay truy cập Internet.

Kết quả plan/tool được ghi event theo key ổn định `plan:n`/`tool:n`. Nếu node bị chạy lại sau lỗi, kết quả đã lưu được dùng lại. Snapshot nguồn trong đề xuất được giữ để người dùng đọc đúng dữ liệu đã ảnh hưởng tới quyết định.

## Duyệt và ghi

```mermaid
flowchart TD
  Pause["Checkpoint chờ duyệt"] --> Decision{"Người dùng quyết định"}
  Decision -->|Từ chối| Rejected["Kết thúc, không ghi ticket"]
  Decision -->|Phê duyệt đúng hash| Resume["Command resume cùng thread"]
  Resume --> Check{"Revision và chỗ nhận việc còn hợp lệ?"}
  Check -->|Không| Blocked["Chặn; cần đề xuất mới"]
  Check -->|Có| Commit["Transaction: ticket và receipt"]
  Commit --> Done["Kết thúc có biên nhận"]
```

Đề xuất chuẩn hóa được băm SHA-256; API quyết định chỉ chấp nhận đúng hash đang chờ, một quyết định cho mỗi run. Request key cho quyết định giúp replay khi mất phản hồi. Không có trường cho client sửa nhóm/ghi chú tại endpoint duyệt.

Node review không có thao tác ghi ticket trước interrupt. Sau resume, apply kiểm quyết định approve, proposal hash, ticket revision và tải nhóm trong transaction `BEGIN IMMEDIATE`. Action có primary key run ID; ghi ticket và receipt cùng commit. Replay sau commit trả biên nhận đã có, không cập nhật lần nữa.

Không gọi LLM trong lúc giữ transaction ghi. Hai DB không có distributed transaction; action receipt là cơ chế bù khoảng lỗi giữa commit nghiệp vụ và checkpoint graph. Không tuyên bố exactly-once cho mọi tool/provider; chỉ hiệu ứng phân công local có khóa idempotency theo run.

## Lưu trữ

| Bảng nghiệp vụ | Khóa và vai trò |
| --- | --- |
| `tickets` | Owner + ticket ID; dữ liệu, revision, nhóm, ưu tiên và note hiện tại |
| `runs` | Run UUID; unique owner/request key; config, đề xuất/hash, quyết định và trạng thái |
| `events` | Unique run/event key; tool calls, output, lỗi và quyết định |
| `actions` | Primary key run ID; một receipt của hiệu ứng ghi |

Alembic v1 chứa DDL cố định cho DB nghiệp vụ. SqliteSaver quản lý schema checkpoint riêng; không chỉnh các bảng checkpoint bằng migration của ứng dụng. Đổi graph/prompt/schema/quy định ảnh hưởng checkpoint cần kế hoạch tương thích và tăng engine version khi cần.

Các trạng thái cuối gồm completed, rejected, stopped, limited, blocked. Lỗi provider/hệ thống là failed, có thể thử tiếp. Startup đánh dấu run queued/running còn sót là interrupted, không tự chạy lại; awaiting_review giữ nguyên. Worker không phải queue bền vững ngoài process.

## Giới hạn và ranh giới tin cậy

Chạy một API process, không thêm nhiều Uvicorn workers vì scheduler và bước đánh dấu job mồ côi thiết kế cho một process. Có tối đa 20 run/phiên và 8 run queued/running toàn app. Cookie HttpOnly/SameSite Strict là nhận dạng ẩn danh; không phải login/RBAC. API giới hạn host/origin loopback, body 256 KiB cho endpoint JSON, không log nội dung/cookie.

Các file DB/checkpoint và phiên browser phải được tin cậy. Chưa có mã hóa dữ liệu, cơ chế backup/restore, TTL/xóa dữ liệu, SSO hoặc phân quyền tổ chức. Với bản này, không mở ra Internet.

Prompt yêu cầu coi nội dung ticket/tool là dữ liệu; allowlist/schema/ràng buộc target/duyệt vẫn do code kiểm. Một LLM bị dẫn sai có thể tạo nội dung note sai hoặc dừng sai; kiểm kỹ thuật không chứng minh tính đúng đắn ngữ nghĩa. Human review cần đọc cả ghi chú, không chỉ tên nhóm.

Cấu hình lưu model tag và base URL, không khóa bất biến byte trọng số Ollama. Nếu tag bị thay model ở máy chủ, lần gọi sau có thể dùng trọng số khác. Trước benchmark thật cần ghi nhận digest và quản lý phiên bản model/prompt chặt hơn; repo chưa giải quyết đầy đủ phần này.
