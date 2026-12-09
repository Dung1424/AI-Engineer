# Kiến trúc repo 09

Repo tách HTTP, điều phối nghiệp vụ, thuật toán và lưu trữ. Giao diện không tự train hoặc tính lại metrics. SQLite là nguồn trạng thái của lần chạy; artifact và báo cáo được lưu cùng run khi worker hoàn tất hợp lệ.

```mermaid
flowchart TD
  UI["Vue: dữ liệu, đánh giá, suy luận"] --> API["FastAPI: schema và phiên"]
  API --> Service["WorkspaceService"]
  Service --> Store["Store: transaction và quyền sở hữu"]
  Store --> DB["SQLite: dữ liệu, run, dự đoán, review"]
  Service --> Jobs["JobManager: hàng đợi trong process"]
  Jobs --> Pipe["TrainingPipeline: subprocess có timeout"]
  Pipe --> Model["Worker: parse, split, fit và score"]
  Jobs --> Store
  Service --> Infer["Kiểm artifact và suy luận"]
```

## Các lớp và trách nhiệm

| Lớp | Vị trí backend | Chịu trách nhiệm |
| --- | --- | --- |
| HTTP | `api/routes.py`, `api/middleware.py` | Endpoint, DTO, giới hạn body, cookie phiên, origin và export |
| Domain | `domain/schemas.py`, `domain/evaluation.py` | Feature whitelist, miền giá trị, công thức metrics |
| Service | `services/workspace.py` | Nhập nguồn, đặt lịch, tải đúng model, điều phối suy luận |
| Job | `services/jobs.py` | Chuyển trạng thái, thực thi tuần tự, ghi kết quả hoặc lỗi |
| Provider | `providers/dataset.py`, `model.py`, `pipeline.py`, `worker.py` | Đọc CSV, thuật toán, serialization và subprocess |
| Repository | `repositories/store.py`, `models.py` | Truy vấn, transaction, quota, idempotency và revision |
| Khởi tạo | `main.py`, `database.py`, `cli.py`, migrations | Wiring dependency, vòng đời app và nâng schema |

Frontend cũng tách: `services/api.ts` giao tiếp HTTP; `composables/useLab.ts` quản lý trạng thái, polling và yêu cầu đang chờ; các component hiển thị biểu đồ, bảng, đánh giá, upload và suy luận. `App.vue` ghép các màn hình.

## Luồng nhập và huấn luyện

1. Trình duyệt gửi CSV hoặc chọn mẫu. API nhận diện chủ sở hữu bằng cookie phiên; provider kiểm toàn bộ nguồn trước khi lưu. Cùng chủ sở hữu và hash nội dung chuẩn hóa thì tái sử dụng dataset đã có.
2. Nút train gửi `request_id` và `tail_percent`. Store đặt run `queued` trong transaction ngắn, kiểm quota và chặn một dataset có hai run đang hoạt động. Cùng key/cùng payload trả lại run; cùng key/khác payload trả 409.
3. JobManager có một luồng thực thi; worker giành run sang `running`. Pipeline xuất dữ liệu vào thư mục tạm rồi chạy Python subprocess riêng. Các thư viện BLAS/OpenMP giới hạn một luồng.
4. Worker chia thời gian, fit hai ứng viên dự đoán trên train, chọn bằng validation; fit Isolation Forest và threshold trên train; chấm validation/test. Incident chỉ dùng đối chiếu.
5. Pipeline kiểm đầu ra và kích thước, trả báo cáo cùng artifact. Store chỉ chấp nhận kết quả nếu run còn `running`, hash nguồn và cấu hình còn khớp; ghi artifact/hash/report vào một lần hoàn tất.
6. Giao diện polling đến trạng thái cuối. Nếu đang xem run cũ, run mới không tự thay kết quả đang mở. Mỗi báo cáo ghi rõ run và ngưỡng thực tế của nó.

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running: Worker nhận việc
  running --> ready: Lưu kết quả hợp lệ
  running --> failed: Lỗi hoặc quá thời gian
  queued --> interrupted: API khởi động lại
  running --> interrupted: API khởi động lại
```

Giới hạn mặc định 120 giây; worker bị dừng và thu hồi khi hết thời gian hoặc app đóng. Khi khởi động lại, run còn queued/running được đánh dấu interrupted, không tự chạy tiếp. Run đã ready trước đó vẫn dùng được. Một lần chạy thất bại vẫn nằm trong lịch sử và quota.

## Luồng suy luận

API nhận đúng bảy feature, không nhận target hoặc incident. Service kiểm chủ sở hữu và run ready, kiểm SHA-256 của byte artifact **trước khi** `joblib.load`, yêu cầu đúng phiên bản scikit-learn, rồi kiểm metadata bundle. Model suy luận ngoài transaction DB. Kết quả lưu cùng input, model hash, source hash, raw score, threshold và thông tin tham khảo test.

Lưu dự đoán kiểm lại request key trong transaction: gọi lại cùng yêu cầu nhận bản ghi trước, không nhân đôi lịch sử. Nếu mạng chưa trả phản hồi, UI giữ key và payload để xác nhận lại; khi đã nhận ACK thì lỗi GET sau đó không khiến gửi train lại.

## Database

| Bảng | Vai trò | Quan hệ và bất biến |
| --- | --- | --- |
| `datasets` | Nguồn parsed bất biến và owner/hash | Unique owner + hash |
| `runs` | Job, cấu hình, báo cáo, artifact BLOB và hash | FK dataset; unique request key trong dataset; tối đa một queued/running mỗi dataset |
| `predictions` | Input và kết quả của từng lần suy luận | FK run; unique request key trong run |
| `reviews` | Đánh giá hiện tại của một dòng cảnh báo | PK run + record, revision tăng khi cập nhật |

Alembic quản lý schema; migration v1 chứa DDL SQLite cố định. Không dùng `create_all` như một chiến lược nâng schema khi app khởi động. Các thay đổi schema sau này cần migration mới.

Transaction ghi bắt đầu bằng `BEGIN IMMEDIATE`, thời gian giữ ngắn; không fit model hoặc suy luận khi giữ khóa ghi. Xóa dataset bị chặn nếu có run hoạt động, nếu được phép thì cascade run, dự đoán, review. Giới hạn: 8 dataset/phiên, 5 run/dataset, 8 job hoạt động toàn app, 50 dự đoán/run. Đây là biện pháp giới hạn tài nguyên bản local.

Review chỉ áp dụng dòng thực sự có cảnh báo. Client gửi revision đã đọc; ghi đè từ tab cũ bị 409, giữ bản nháp để người dùng xử lý. Review không sửa incident, model hoặc metrics. Bảng giữ đánh giá mới nhất, **chưa có nhật ký mọi lần sửa review**.

## Ranh giới vận hành và bảo mật

Chạy một API process, một JobManager; không dùng nhiều `uvicorn --workers` vì hàng đợi và xử lý job mồ côi thiết kế cho một process. SQLite cục bộ, không có queue phân tán hoặc phục hồi job tự động.

Cookie `signal_lab_session` là nhận dạng phiên ẩn danh, HttpOnly/SameSite Strict; mất cookie nghĩa là không còn truy cập nguồn phiên cũ qua API. Không phải hệ thống đăng nhập. API giới hạn host/origin loopback, kích thước body, trả no-store và log metadata; không công khai API này như một dịch vụ có tài khoản.

Joblib có thể thực thi mã khi load. Repo chỉ load artifact do worker của chính app tạo, không cung cấp upload model. Hash phát hiện thay đổi byte, không bảo vệ trước kẻ đã có quyền sửa cả DB và hash. Cần tin cậy máy và database; không nhận artifact từ nguồn lạ. Chuyển sang triển khai thật cần xác thực, quyền truy cập, chính sách lưu/xóa, giám sát tài nguyên, backup, queue bền vững và đánh giá model trên dữ liệu đại diện — các phần này chưa triển khai ở repo này.
