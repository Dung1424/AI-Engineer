# Kiến trúc repo 07

Đây là modular monolith chạy local: Vue gọi FastAPI qua Vite proxy `/api`; API điều phối dịch vụ, job worker chạy model và repository lưu SQLite. Tách trách nhiệm để có thể thay model hoặc database mà không đưa logic nghiệp vụ vào route/component. Chưa có một “kiến trúc chuẩn” duy nhất cho mọi hệ thống AI; cấu trúc này phù hợp bản ghi ngắn và một máy.

## Các lớp

| Lớp | File/thư mục | Trách nhiệm |
| --- | --- | --- |
| HTTP | `api/routes.py`, `api/middleware.py` | Schema request, phiên, origin, body limit, lỗi và request ID |
| Điều phối | `services/calls.py` | Upload, mẫu, hiệu chỉnh, kiểm model trước khi nhận job |
| Điều phối nền | `services/jobs.py` | Một executor, claim job, gọi pipeline, kiểm kết quả, ghi trạng thái |
| Quy tắc | `domain/schemas.py`, `validation.py`, `extractive.py` | Giới hạn đoạn, quote, schema và thuật toán baseline |
| Tích hợp | `providers/audio.py`, `asr.py`, `ollama.py` | FFmpeg, Whisper, HTTP LLM |
| Cách ly xử lý | `providers/pipeline.py`, `worker.py` | Subprocess có timeout, stop event và file tạm |
| Lưu trữ | `repositories/models.py`, `calls.py`, `database.py` | Transaction, owner scope, revision, snapshot và FK |
| Giao diện | `composables/useCalls.ts`, `components/` | Poll trạng thái, bản nháp, chọn nguồn, phát audio và form |

Domain không đọc cookie/request và không gọi database. Provider không tự quyết định report nào là hiện hành. Repository không chạy model trong transaction. Service nối các phần này.

## Ba luồng chính

```mermaid
flowchart TD
    A["Giao diện Vue"] --> B["FastAPI và phiên"]
    B --> C["CallService"]
    C --> D["FFmpeg chuẩn hóa"]
    D --> E["Lưu âm thanh SQLite"]
    C --> F["Đặt job có revision"]
    F --> G["Một JobManager"]
    G --> H{"Loại xử lý"}
    H --> I["Whisper: âm thanh → đoạn chữ"]
    H --> J["Baseline hoặc Ollama: chữ → ghi chú"]
    I --> K["Kiểm kết quả và phiên bản nguồn"]
    J --> K
    K --> L["Lưu snapshot và trạng thái job"]
    A --> M["GET trạng thái khi job active"]
    L --> M
```

**Upload:** API đọc byte có giới hạn → FFprobe kiểm track/duration → FFmpeg giải mã và chuẩn hóa → kiểm số frame → SHA-256 WAV → lưu theo owner. File trùng trong cùng phiên trả bản đã có, không reset transcript. Raw upload không lưu lâu dài; WAV chuẩn hóa là audio để nghe/ASR. Mẫu được seed thêm bản tham chiếu lần đầu.

**Chép lời:** POST job nhận `revision` và `request_id` → transaction đặt job queued, khóa một job active/bản ghi → trả 202 → executor claim running → subprocess kiểm trọng số và chạy Whisper → validate đoạn → transaction kiểm nguồn vẫn khớp → thêm transcript vN+1, giữ report cũ trong lịch sử → succeeded.

**Tạo ghi chú:** cùng cơ chế job nhưng chụp phiên bản bản chép lúc đặt. Worker chạy baseline hoặc Ollama, trả JSON. Manager kiểm schema/citation rồi repository ghi report trỏ đúng `(call_id, transcript_version)`. Lỗi không ghi report nửa chừng và không làm mất report trước.

Hiệu chỉnh chữ và đối chiếu là các request ngắn, dùng CAS và không nhận khi cùng bản ghi có job active. Chỉ sửa text, không thêm/xóa/đổi ID đoạn hoặc chỉnh timestamp. Hiệu chỉnh tạo version mới; report hiện hành chỉ lấy từ version hiện hành, nên UI yêu cầu tạo lại.

## Database: bốn bảng

```mermaid
erDiagram
    calls ||--o{ transcripts : versions
    calls ||--o{ reports : owns
    transcripts ||--o{ reports : source
    calls ||--o{ jobs : processes
```

| Bảng | Nội dung và ràng buộc |
| --- | --- |
| `calls` | Owner hash, title, canonical audio BLOB/hash, duration, revision, current_version; unique owner/audio_hash |
| `transcripts` | Version, source reference/whisper/manual, engine/fingerprint, language, segments/warnings; unique call/version |
| `reports` | Source version, provider/model fingerprint, content JSON, review_status/note; composite FK tới transcript |
| `jobs` | Request ID, payload hash, kind/provider/language, status, captured revision/version, lỗi/thời gian; unique call/request ID; partial unique cho một active job/call |

SQLite bật foreign keys, xóa call cascade transcript/report/job. Mỗi transaction ghi bắt đầu `BEGIN IMMEDIATE`, nên kiểm điều kiện và ghi được tuần tự giữa các writer. Một số đọc snapshot dùng cùng transaction để nhìn dữ liệu nhất quán; không giữ khóa lúc FFmpeg/model chạy. Database có migration Alembic, không tự `create_all` trên mỗi request.

Transcript là snapshot bất biến. Report giữ nguồn và nội dung đã sinh; trạng thái/note đối chiếu của report có thể cập nhật. **Chưa có bảng audit cho mọi lần đổi review**, nên không coi đây là lịch sử duyệt đầy đủ của doanh nghiệp.

## Job, retry và lỗi

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: claim
    running --> succeeded: kiểm và lưu thành công
    running --> failed: lỗi hoặc timeout
    queued --> interrupted: server dừng hoặc restart
    running --> interrupted: server dừng hoặc restart
    succeeded --> [*]
    failed --> [*]
    interrupted --> [*]
```

Job hoàn tất không tự đổi lại queued. Người dùng chạy lại tạo `request_id` mới; gửi lại đúng lệnh chưa biết ACK dùng ID cũ. ID cũ với payload khác trả 409. Replay ID cũ được kiểm trước readiness/revision, nên có thể lấy lại ACK dù model sau đó không còn sẵn sàng. Key chỉ tồn tại trong giới hạn bản ghi; xóa bản ghi thì lịch sử key cũng xóa.

Revision được chụp sau khi đặt job, source version chụp cùng transaction. Lúc hoàn tất kiểm lại cả hai. Nếu nguồn đã đổi ngoài luồng thông thường, kết quả cũ bị từ chối. UI giữ câu chữ và ghi chú đang sửa khi server trả 409; người dùng cần đọc bản mới rồi quyết định sửa tiếp.

Hàng đợi trạng thái lưu DB, nhưng executor **không phải durable queue**: một API process với một worker; không dùng `uvicorn --workers > 1`. Startup đánh dấu queued/running cũ là interrupted; chưa có tự resume, lease, scheduler hay distributed lock. Ngưỡng toàn cục 8 active job là giới hạn tài nguyên local, chưa phải chống lạm dụng ở dịch vụ public.

Whisper tối đa mặc định 240 giây; FFprobe 10 giây, decode 30 giây; Ollama HTTP mặc định 120 giây và subprocess có hạn thêm 15 giây. Stop event hoặc quá deadline sẽ kill subprocess và chờ nó thoát; thư mục tạm được dọn. Đóng API vẫn giữ những kết quả đã commit.

## Audio, nguồn và phiên

Native audio dùng endpoint owner-scoped trả WAV. Hỗ trợ một byte range (`206`, suffix/open range), range sai trả 416 để tua trên trình duyệt. Endpoint không nhận file path hoặc URL tùy ý. UI dùng đúng transcript của snapshot khi bấm citation, không ghép report cũ với chữ mới.

Cookie token ngẫu nhiên HttpOnly/SameSite Strict, DB chỉ lưu hash owner. Mọi read/write/audio/export kiểm owner. Host/origin giới hạn loopback, body có trần, response no-store, log metadata không ghi transcript/cookie. Ollama bị giới hạn HTTP loopback, không nhận cấu hình URL từ người dùng cuối.

Đây vẫn là ứng dụng local: HTTP cookie chưa Secure vì không có HTTPS; không có tài khoản, quyền theo đội, mã hóa DB hoặc lịch xóa tự động. Nâng lên dịch vụ thật cần thiết kế riêng các phần đó, tách durable worker và lưu audio ngoài DB khi dung lượng lớn. Repo hiện không triển khai hạ tầng theo phạm vi học đã chọn.
