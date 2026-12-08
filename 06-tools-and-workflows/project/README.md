# Project — Workflow báo cáo CSV có kiểm tra và phục hồi

Bạn xây một luồng nhận dataset đã chọn, kiểm dữ liệu, tính tổng bằng Python, tạo nháp và lưu báo cáo sau khi duyệt. Mục đích là học **điều phối và tính nhất quán**. Số liệu do code tính; không gửi toàn bộ bảng cho model tự cộng.

Core không gọi LLM. Agent demo là nhánh học riêng để quan sát model chọn tool trong phạm vi đọc. “Công bố” trong project nghĩa là thêm record vào **SQLite cục bộ**, không đăng web, gửi email hay ghi dịch vụ khác.

## 1. Đầu vào và đáp án biết trước

`dataset_id=sample-sales` trỏ tới [CSV giả lập](../data/README.md): 5 dòng, 12 sản phẩm, tổng **91.45 USD**. `invalid-sales` có mã đơn trùng và phải thất bại ở validate. Request không được gửi đường dẫn file hoặc câu SQL tùy ý.

Một run giữ bản chụp CSV và SHA256. Sửa file gốc sau start không làm thay đổi dữ liệu của run đang chạy. Schema giới hạn kiểu và cấu trúc; phép kiểm domain mới xác định mã đơn trùng, vùng sai hoặc định dạng giá sai.

## 2. Kiến trúc từng lớp

| File/lớp | Trách nhiệm | Không nên nhét vào đây |
| --- | --- | --- |
| `api.py` / `cli.py` | Nhận input, gọi engine, trả JSON/mã lỗi | Phép cộng doanh số hoặc SQL nghiệp vụ rải rác |
| `schemas.py` | Input/output contract, cấm trường dư và ép kiểu ngầm | Quyền review hay quyết định chuyển bước |
| `engine.py` / `WorkflowEngine` | State machine, version, budget, review, transaction boundary | Chọn tool tự do bằng văn bản model |
| `executor.py` / `ToolExecutor` | Allowlist, schema, effect, deadline, retry, event | Duyệt/công bố thay engine |
| `tools.py` | Validate CSV, tính Decimal, render Markdown có hash | Đọc file tùy ý hoặc tự mở kết nối DB |
| `datasets.py` | Catalog dataset, giới hạn file, snapshot dữ liệu | Cho model chọn bất kỳ đường dẫn nào |
| `repository.py` / `Repository` | SQLite, load/save state, event, publication | Prompt hoặc chọn bước nghiệp vụ |
| `agent_demo.py` | Planner có giới hạn và vòng tool calling riêng | Thay state machine chính hoặc có quyền publish |
| `config.py` / `errors.py` | Cấu hình giới hạn, phân loại lỗi | Điều kiện nghiệp vụ rải rác không có tên |

```mermaid
flowchart TD
    A["CLI hoặc FastAPI"] --> B["WorkflowEngine"]
    B --> C["ToolExecutor"]
    C --> D["Tool: validate, aggregate, render"]
    B --> E["Repository"]
    E --> F["SQLite: runs, events, publications"]
    G["Catalog CSV"] --> H["Snapshot"]
    H --> B
```

Khi chuyển sang dự án lớn hơn, có thể tách tool thành adapter dịch vụ, engine thành workflow framework, repository thành PostgreSQL. Giữ ranh giới trách nhiệm trước; không cần thêm lớp trừu tượng chỉ để có nhiều thư mục.

## 3. Luồng dữ liệu và trạng thái

| Thao tác | Trạng thái trước → sau | Dữ liệu tạo thêm |
| --- | --- | --- |
| `start` | Chưa có → `created` | Snapshot, request fingerprint; version 0 |
| `advance` | `created` → `validated` | Danh sách dòng hợp lệ |
| `advance` | `validated` → `aggregated` | Tổng chung và từng nhóm |
| `advance` | `aggregated` → `awaiting_review` | Markdown và SHA256 của chính nội dung này |
| `review approve` | `awaiting_review` → `approved` | Quyết định gắn hash đã xem |
| `advance` | `approved` → `completed` | Publication và state cùng một transaction |

Mỗi lần thay đổi state thành công tăng `version` một đơn vị. Trong happy path, các version lần lượt là 0, 1, 2, 3, 4, 5. `step_count` tăng khi thử bước công việc hoặc publish, không tăng ở review/resume. Retry bên trong một bước vẫn tính là cùng bước nhưng có các event attempt riêng.

```mermaid
stateDiagram-v2
    [*] --> created
    created --> validated: validate
    validated --> aggregated: aggregate
    aggregated --> awaiting_review: render
    awaiting_review --> approved: duyệt đúng hash
    awaiting_review --> rejected: từ chối
    approved --> completed: ghi local
    created --> blocked: hết retry tạm thời
    blocked --> created: resume về bước cũ
    created --> failed: dữ liệu sai
    approved --> cancelled: cancel
    completed --> [*]
```

Để hình gọn, nhánh lỗi/cancel không lặp trên mọi nút. Thực tế ba bước tool đều có thể `blocked` hoặc `failed`; resume trở về chính `blocked_from`; cancel áp dụng mọi trạng thái chưa terminal. `completed`, `failed`, `rejected`, `cancelled` đã kết thúc. Run `failed` không được resume; sửa nguồn và tạo run/key mới. `blocked` cần xử lý nguyên nhân rồi resume; gọi lại vô hạn không giúp dữ liệu sai thành đúng.

## 4. Chạy demo để biết đích đến

Sau [setup](../00-setup/README.md), đứng trong thư mục chặng:

```bash
python project/demo.py
```

Demo tự approve fixture đã biết đáp án để kiểm toàn đường chạy. Đây là **kịch bản minh họa**, không mô phỏng một người thật đọc và phê duyệt. Đầu ra:

| File trong `outputs/report-capstone/` | Nội dung |
| --- | --- |
| `demo.sqlite3` | Run demo, events và publication bền trên máy |
| `final-report.md` | Báo cáo 91.45 USD |
| `sample-run.json` | Snapshot, state, kết quả và hash |
| `sample-events.json` | Sự kiện đã commit theo thứ tự |
| `agent-scripted.json` | Kết quả vòng tool calling mặc định nếu chạy agent demo |

Chạy lại demo trên cùng fixture/key sẽ dùng lại run đã hoàn thành. DB demo tách DB CLI mặc định `workflow.sqlite3`. Mở [bài 08.02](../08-report-project-and-api/lessons/02-cli-review-and-publication.md) và tự làm phần CLI sau để hiểu từng bước.

## 5. Đi từng bước bằng CLI

Lệnh `report-flow` được cài cùng project. Các lệnh dưới chạy từ thư mục chặng. `--db` là option **trước tên subcommand**; nếu bỏ thì dùng `outputs/report-capstone/workflow.sqlite3`.

```bash
report-flow start --dataset sample-sales --request-key learning-001
```

Trong JSON vừa trả, copy giá trị `run_id` và gán vào biến. Ví dụ bên dưới là chỗ để bạn dán giá trị, không phải một run có sẵn:

```bash
run_id="PASTE_RUN_ID_HERE"
report-flow inspect --run-id "$run_id"
report-flow run-to-review --run-id "$run_id"
```

Lúc này phải là `awaiting_review`, version 3 nếu đi đúng happy path. Đọc `aggregate` và toàn bộ `draft.markdown`; đối chiếu 5 dòng/12 món/91.45 với CSV, rồi copy `draft.report_sha256`. **Chỉ review sau khi đã xem nội dung.**

```bash
report_hash="PASTE_DRAFT_SHA256_HERE"
report-flow review --run-id "$run_id" --expected-version 3 --decision approve --report-sha256 "$report_hash"
report-flow advance --run-id "$run_id" --expected-version 4
report-flow events --run-id "$run_id"
```

Kết quả cuối `completed`, version 5, có `publication_id`. Nếu từng thao tác thêm, đừng giữ số version mẫu: `inspect` rồi dùng version hiện tại. Dùng `--decision reject` để kết thúc ở `rejected`; chạy lại bài bằng key khác nếu muốn thử happy path.

Muốn học ở DB riêng, gán đường dẫn trong project rồi thêm option ở **mọi** lệnh:

```bash
report-flow --db outputs/report-capstone/practice.sqlite3 start --dataset sample-sales --request-key practice-001
```

Chạy `--help` hoặc `review --help` để xem arguments. Nếu báo conflict, đọc state hiện tại thay vì tự tăng version để ép yêu cầu cũ chạy.

## 6. API với cùng engine

```bash
python -m uvicorn report_flow.api:app --host 127.0.0.1 --port 8004
```

Mở [Swagger](http://127.0.0.1:8004/docs) để nhập request và xem response. Dừng bằng Ctrl+C khi học xong. Không có giao diện CRUD ở chặng này; Swagger giúp quan sát HTTP và state mà không thêm tầng frontend.

| Method/path | Body JSON | Ý nghĩa |
| --- | --- | --- |
| `GET /health` | Không | Xác nhận chế độ deterministic/local |
| `POST /runs` | `{"dataset_id":"sample-sales","request_key":"api-001"}` | Start hoặc lấy lại run cùng fingerprint |
| `GET /runs/{run_id}` | Không | Đọc state/version hiện tại |
| `POST /runs/{run_id}/advance` | `{"expected_version":0}` | Chạy một bước; dùng version mới mỗi lần |
| `POST /runs/{run_id}/review` | `{"expected_version":3,"decision":"approve","report_sha256":"HASH_FROM_DRAFT"}` | Duyệt đúng bản đã đọc |
| `POST /runs/{run_id}/resume` | `{"expected_version":2}` | Ví dụ version, phải lấy thực tế khi blocked |
| `POST /runs/{run_id}/cancel` | `{"expected_version":0}` | Hủy run chưa terminal |
| `GET /runs/{run_id}/events` | Không | Sự kiện đã commit |
| `GET /publications/{report_id}` | Không | Đọc báo cáo đã lưu local |

Happy path: start → advance version 0 → advance 1 → advance 2 → đọc nháp → review version 3/hash → advance 4 → đọc publication. Các số là ví dụ khi không có thao tác xen vào.

`404` nghĩa là ID không có; `409` là key/state/version/hash xung đột; `422` là request/schema hoặc dataset trước start không hợp lệ. Request advance hợp lệ nhưng **tool lỗi** có thể trả HTTP 200 với `status=failed` hoặc `blocked`: phải đọc state, không chỉ nhìn mã HTTP. `expected_version=true` bị từ chối, không coi bool là int.

API chưa có đăng nhập/phân quyền reviewer; hash/version bảo vệ tính nhất quán chứ không xác thực người duyệt. Chỉ dùng cấu hình này trên localhost. Auth, quyền theo tenant, audit danh tính và bảo vệ dữ liệu cần bổ sung trước triển khai thật.

## 7. Vì sao giữ state nhất quán?

**Request lặp.** `request_key` unique; fingerprint gồm dataset ID, hash snapshot và workflow version. Cùng key+cùng fingerprint trả cùng run; cùng key nhưng dữ liệu khác báo 409. Key mới vẫn có thể tạo run mới với dữ liệu cũ: idempotency là theo yêu cầu logic, không tự cấm mọi báo cáo cùng dữ liệu.

**Version và cạnh tranh.** Engine mở `BEGIN IMMEDIATE`, đọc state và so expected version trong transaction. Hai caller cùng version 0: một caller commit, caller sau đọc version mới và bị chặn. Test hai thread xác minh hành vi này. Đây là writer lock SQLite kết hợp kiểm version, không giả vờ một lệnh SQL CAS độc lập.

**Publish local.** INSERT publication, cập nhật state và event commit trong cùng một SQLite transaction. Crash trước commit rollback cả ba; retry tiếp từ `approved`. Unique `run_id` ở publications cũng chặn record trùng. `advance` lại trên completed với version hiện tại trả state cũ, không thêm publication/event. Version cũ vẫn conflict.

**Ngoài một database.** Gửi email/API bên ngoài không nằm trong transaction SQLite. Nếu gửi thành công rồi crash trước lưu checkpoint, retry có thể gửi lần nữa. Khi triển khai cần idempotency bên nhận, outbox/reconciliation hoặc quy trình bù; không được suy rộng demo này thành “exactly once mọi nơi”. Chặng này giải thích outbox nhưng chưa triển khai worker/outbox.

**Trace.** Event và state cùng transaction; crash trước commit có thể mất cả event attempt. Đây là trace bền của phần đã commit, không là log kiểm toán bất biến ghi mọi lần thực thi. Không bật dump raw CSV/prompt vào log công cộng.

## 8. Lỗi, deadline và giới hạn thực tế

Executor cho tối đa 2 attempts mỗi tool step, chỉ retry `TransientToolError`/`ToolTimeout`. Core retry ngay để lab nhanh; bài tự làm có exponential delay để hiểu backoff, **không nói rằng core đã sleep/backoff/jitter**. Lỗi dữ liệu hoặc tool ngoài allowlist không retry.

Deadline mặc định 0.5 giây là **cooperative**: kiểm trước/sau handler và tại các vòng xử lý dữ liệu. Nó không kill được code blocking tùy ý. Muốn hard timeout phải có cơ chế hủy/isolation phù hợp. Cancel ở đây chặn bước kế tiếp sau transaction hiện tại, không ngắt giữa phép tính đang giữ khóa.

Mỗi run tối đa 8 bước; retry trong một bước không tăng riêng `step_count`; resume không reset ngân sách. Workflow version thay đổi sẽ chặn run cũ, chưa có migration state. Byte/row limits giữ tool ngắn; engine giữ transaction trong lúc chạy tool nên không đưa LLM/network call dài vào boundary này. Production cần thiết kế lease/checkpoint/worker và quan sát cạnh tranh phù hợp tải.

## 9. Quan sát tool calling có giới hạn

```bash
python -m report_flow.agent_demo
```

Mặc định planner viết sẵn gọi validate rồi aggregate: 3 lượt planner, 2 calls, facts.total 91.45. Nó minh họa giao thức, **không là bằng chứng chất lượng agent LLM**. Allowlist chỉ hai tool đọc; không có quyền review/publish. Model text và `facts` là hai trường riêng. `model_finished` nhưng facts rỗng chưa đạt mục tiêu tính báo cáo.

Tùy chọn sau khi bạn tự cài Ollama và tải model **có hỗ trợ tool calling** vừa RAM máy. Copy đúng tên từ `ollama list`, không gõ nguyên placeholder:

```bash
export OLLAMA_CHAT_MODEL="YOUR_INSTALLED_TOOL_MODEL"
export OLLAMA_BASE_URL="http://127.0.0.1:11434"
python -m report_flow.agent_demo --planner ollama
```

Adapter gửi `/api/chat`, stream false, tools schema, tối đa 4 lượt/4 calls; timeout HTTP 60 giây mỗi request, không là total wall-clock budget. Provider lỗi hoặc thiếu model thì báo lỗi, không tự chuyển sang scripted. Đã kiểm hợp đồng bằng MockTransport; **chưa chạy/đánh giá với Ollama thật trên máy này**. Tài liệu provider và model có thể thay đổi; đối chiếu [nguồn gốc](../SOURCES.md) khi dùng.

## 10. Tự kiểm và đọc code

```bash
python -m pytest project/tests -q
python 08-report-project-and-api/example.py
```

28 tests kiểm số liệu, schema, gate review, key lặp, dữ liệu thay đổi, version cũ/cạnh tranh, restart, lỗi tạm thời, budget và rollback khi crash. Lab API dùng TestClient/DB tạm, không mở server. Các test adapter dùng mock; không đo độ chính xác model thật, tải lớn hay bảo mật production.

Đọc theo thứ tự: `schemas.py` → `tools.py` → `executor.py` → `engine.py` → `repository.py` → `cli.py`/`api.py` → `agent_demo.py`. Sau mỗi file, tìm một test chứng minh trách nhiệm vừa đọc. Kết thúc khi bạn tự mô tả được lỗi nào nên retry, dữ liệu nào nằm trong checkpoint và tác dụng nào cần kiểm soát riêng.

[Mục lục chặng](../README.md) · [Môi trường đã kiểm](../ENVIRONMENT.md)
