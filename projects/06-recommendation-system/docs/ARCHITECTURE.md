# Kiến trúc và luồng xử lý

## 1. Tách hai luồng trước khi nhìn các lớp

```mermaid
flowchart TB
  Catalog["Catalog và metadata"] --> Build["Build offline: pandas và scikit-learn"]
  Events["Tương tác cộng đồng trước mốc"] --> Build
  Build --> Artifact["Artifact JSON: ma trận và fingerprint"]
  Artifact --> Model["Model chỉ đọc trong API"]
  Session["Hồ sơ phiên trong SQLite"] --> Rank["Lọc, tính điểm, xếp hạng"]
  Model --> Rank
  Rank --> UI["Thẻ gợi ý và bằng chứng"]
```

**Offline:** chuẩn bị model từ catalog và cộng đồng mẫu. **Online:** đọc hồ sơ hiện tại rồi dùng model đã nạp để tính gợi ý. Bấm thích cập nhật hồ sơ, không tự fit lại TF-IDF hay thay đổi cộng đồng mẫu.

## 2. Các lớp

```mermaid
flowchart TB
  Vue["Vue: tương tác và quản lý trạng thái"] --> API["Middleware và routes FastAPI"]
  API --> Service["RecommendationService"]
  Service --> Domain["Chính sách tín hiệu và xếp hạng"]
  Service --> Repository["ProfileRepository"]
  Service --> Provider["Dataset và artifact model"]
  Repository --> DB["SQLite: trạng thái và ledger"]
```

| Lớp | File chính | Vai trò |
| --- | --- | --- |
| Ghép dependency | `main.py`, `config.py` | Settings, engine/session, dataset, model, service và readiness |
| Biên HTTP | `api/middleware.py`, `routes.py` | Cookie owner, Host/Origin/body, schema strict và mã lỗi |
| Điều phối | `services/recommendations.py` | Chọn use case, lấy snapshot, gọi domain, kiểm revision cuối |
| Quy tắc | `domain/profile.py`, `ranking.py`, `schemas.py` | Trọng số, thay đổi trạng thái, lọc và xếp hạng có bằng chứng |
| Dữ liệu/model | `providers/dataset.py`, `model.py` | Chia thời gian, fit, lưu/load artifact và kiểm tính hợp lệ |
| Lưu trữ | `repositories/profiles.py`, `models.py` | Scope phiên, transaction, chống gửi trùng và nhật ký |
| Frontend | API client, `useRecommendations`, các component | Gửi ý định, chờ server, hiển thị trạng thái đúng và xử lý retry |

Đường dẫn Python trong bảng tính từ `backend/src/recommendation/`. Domain xếp hạng không biết HTTP hay SQLite. Repository không chạy thuật toán gợi ý. Frontend không tự xếp lại kết quả dựa trên phỏng đoán sở thích.

## 3. Build model

`recommendation build-model` đọc dữ liệu, kiểm ID duy nhất và loại sự kiện, chuẩn hóa thời gian UTC rồi tách bằng mốc toàn cục. Catalog giả định có sẵn trước mốc; tương tác từ mốc trở đi chỉ nằm trong tập tương lai.

TF-IDF fit trên tiêu đề, mô tả, chủ đề và nhãn lặp ba lần; dùng word unigram/bigram, strip accents, sublinear TF. Ma trận content là cosine của các vector L2. Cộng đồng dùng pivot user–item, max trọng số xem/thích, tính item cosine rồi giảm điểm bằng cooccurrence.

Artifact lưu IDs theo đúng thứ tự ma trận, content similarity, collaborative similarity, cooccurrence, popularity counts, mốc, thống kê train và fingerprint. File JSON được ghi vào file tạm rồi `os.replace()`; không dùng pickle. Envelope có SHA-256 để phát hiện hỏng file, không phải chữ ký chống người có quyền sửa cả artifact.

Khi API nạp: kiểm checksum, fingerprint nguồn/recipe, thứ tự IDs, shape, số hữu hạn, miền giá trị, đối xứng và đường chéo. Ma trận đã load chuyển thành chỉ đọc. Artifact thiếu/lỗi cho trạng thái unavailable; catalog/hồ sơ vẫn đọc được, gợi ý trả 503. Sửa dữ liệu hoặc recipe cần build rồi restart API; không hot-reload một nửa model.

## 4. Một lần bấm Yêu thích

1. UI tạo `request_id` và gửi item, trạng thái muốn đặt, revision hiện tại.
2. Middleware suy owner từ cookie; schema không cho client gửi owner và không tự ép chuỗi `"true"` thành boolean.
3. Service kiểm item tồn tại, chuyển ý định thành thay đổi trạng thái.
4. Repository mở transaction `BEGIN IMMEDIATE`, kiểm ledger theo owner + request ID **trước** khi kiểm revision.
5. Nếu request từng được xử lý với cùng nội dung, trả duplicate, không ghi lại. Nếu cùng mã nhưng khác nội dung, trả 409.
6. Với request mới, kiểm revision và quota; cập nhật trạng thái, tăng revision nếu có thay đổi thực, ghi nhật ký rồi commit.
7. UI tải lại hồ sơ và lấy gợi ý cho revision mới. Không tự tăng lượt xem/thích trước khi server xác nhận.

Vì ledger được kiểm trước revision, retry một yêu cầu đã hoàn tất vẫn an toàn sau khi có thao tác khác. Hash ý định không bao gồm revision/request ID; một mã cũ không thể được dùng để đổi sang item khác. Thao tác không làm thay đổi trạng thái vẫn có nhật ký nhưng không làm tăng revision; lượt xem đóng góp chặn ở 3.

## 5. Một lượt lấy gợi ý

Service lấy snapshot theo owner/revision rồi đóng transaction. Domain tạo trọng số hồ sơ, lọc ứng viên, tính ba kênh, chọn fallback/trọng số, lấy các mục có điểm dương và top-k. Sau khi tính, repository kiểm lại revision; nếu dữ liệu vừa đổi thì trả 409 thay vì kết quả cũ.

Response có requested/effective mode, fallback reason, active weights, số ứng viên, số nguồn tín hiệu, fingerprint, revision, điểm và bằng chứng từng item. Lý do chính lấy từ kênh đóng góp lớn nhất; nguồn content/CF được chọn bằng cùng hạng tử đã góp vào điểm.

Điểm không được biến thành phần trăm xác suất. Các phần trăm ở bảng luồng là **trọng số phối hợp**, không phải xác suất thích hay độ chính xác.

## 6. Ba bảng trong SQLite

| Bảng | Khóa/ràng buộc | Dùng vào đâu |
| --- | --- | --- |
| `profiles` | Owner là khóa chính, có revision | Phiên bản hồ sơ |
| `item_states` | Owner + item; views trong 0–3 | Trạng thái hiện hành để tính gợi ý |
| `feedback_events` | Unique owner + request ID, FK profile | Idempotency, ý định, revision áp dụng và lịch sử |

Catalog và model không lưu trong SQLite; được đọc từ dữ liệu/artifact cố định lúc startup. Đặt lại hồ sơ xóa trạng thái nhưng giữ ledger, nên retry request reset cũ không xóa các sở thích mới phát sinh sau đó.

Lịch sử là audit của yêu cầu, không phải nguồn tính sở thích bằng cách cộng mọi sự kiện like. Bỏ thích phải làm mất trạng thái thích, còn lượt xem cũ vẫn có thể giữ trọng số dương.

## 7. Trạng thái UI và lỗi không rõ đã ghi hay chưa

API client phân biệt lỗi 4xx với lỗi mạng/5xx. Sau lỗi mạng ở thao tác ghi, composable giữ nguyên command và mã yêu cầu, khóa thao tác mới, hiện **Thử lại thao tác**. Retry dùng đúng mã; không tạo lượt xem mới. Nếu ghi đã xác nhận nhưng lần đọc lại thất bại, không gửi lại thao tác ghi.

Pending command nằm trong bộ nhớ tab hiện tại, chưa có outbox bền qua đóng/reload trang. Đây là giới hạn local được giữ rõ; hệ thống có thao tác tài chính hoặc dữ liệu quan trọng cần thiết kế phục hồi mạnh hơn. Sau reload, luôn đọc trạng thái server trước khi thao tác mới.

Các bộ lọc catalog và đề xuất độc lập. Catalog vẫn hiển thị mục ẩn/thích để quản lý; danh sách gợi ý thực thi bộ lọc nghiệp vụ. Nội dung dùng nội suy Vue, không dùng `v-html` với dữ liệu nguồn.

## 8. Biên truy cập và phạm vi mở rộng

Cookie ngẫu nhiên HttpOnly/SameSite Strict, backend băm thành owner; mọi truy vấn trạng thái/ledger giới hạn owner. Cookie HTTP local chưa thay thế auth production. Host/Origin loopback và body tối đa 64 KiB; log chỉ route, request ID, status, duration, không ghi sở thích/cookie.

Model item–item đầy đủ là baseline chính xác cho catalog nhỏ, không phải kiến trúc phục vụ hàng triệu tài nguyên. Khi mở rộng: cần pipeline cập nhật dữ liệu, consent/auth, exposure log, candidate retrieval, ranking, exploration/diversity, đo online và quản lý phiên bản triển khai. Hạ tầng chưa nằm trong repo này.
