# Kiến trúc và luồng xử lý

## 1. Các lớp và trách nhiệm

```mermaid
flowchart TB
  UI["Vue: thư viện, truy vấn, nguồn"] --> API["FastAPI: middleware và routes"]
  API --> Service["SearchService: điều phối use case"]
  Service --> Provider["LocalEncoder: process model có timeout"]
  Service --> Repo["CatalogRepository: scope và transaction"]
  Provider --> Models["Model local đã kiểm hash"]
  Repo --> DB["SQLite: tài nguyên và chỉ mục"]
```

| Lớp | File chính | Chịu trách nhiệm |
| --- | --- | --- |
| Cấu hình/composition | `config.py`, `main.py` | Đọc settings, ghép dependency, kiểm migration khi khởi động |
| Biên HTTP | `api/middleware.py`, `api/routes.py` | Cookie phiên, Origin/Host/body limit; schema; chuyển yêu cầu cho service |
| Điều phối | `services/search.py` | Thêm mẫu, chọn model, tạo chỉ mục, tìm và kiểm snapshot |
| Quy tắc thuần | `domain/schemas.py`, `domain/ranking.py` | Giới hạn input; kiểm vector, cosine, gộp đoạn, lọc/top-k |
| Tích hợp model | `providers/encoder.py`, `worker.py`, `bundles.py` | Tách process, timeout, sanitization, model offline, tokenizer/preprocess |
| Lưu trữ | `repositories/catalog.py`, `models.py` | Owner scope, chống trùng, revision, ghi chỉ mục nguyên tử |
| Giao diện | `composables/useSearch.ts`, `services/api.ts`, components | Trạng thái tải/lỗi, thao tác, mở nguồn; không tự tính thứ hạng |

Đường dẫn Python trong bảng tính từ `backend/src/semantic_search/`. Routes không chứa thuật toán embedding; worker không truy cập database; repository không khởi tạo model. `create_app(settings, encoder)` cho phép thay provider khi kiểm thử.

## 2. Không gian vector

```mermaid
flowchart TB
  Note["Văn bản nguồn"] --> Chunk["Chia theo token, chồng 24 token"]
  Chunk --> Text["MiniLM đa ngôn ngữ"]
  Question["Câu tìm tiếng Việt"] --> Text
  Text --> TextSpace["384 chiều: chỉ mục văn bản"]
  Photo["Ảnh đã làm sạch"] --> Vision["CLIP: nhánh ảnh"]
  Description["Mô tả tiếng Anh"] --> Language["CLIP: nhánh văn bản"]
  Vision --> ImageSpace["512 chiều: không gian ảnh–văn bản"]
  Language --> ImageSpace
```

Cả query và dữ liệu đều chuẩn hóa L2. Ảnh dùng cùng preprocessing CLIP: resize/crop đầu vào theo model, cùng mean/std và QuickGELU đúng checkpoint. Không có thao tác trộn vector MiniLM với CLIP. Text query quá cửa sổ token bị từ chối để tránh cắt ngầm; văn bản nguồn dài được chia đoạn.

## 3. Thêm dữ liệu

**Văn bản:** Pydantic kiểm tiêu đề/nội dung → service kiểm lại schema → repository tính hash nội dung → trong transaction ngắn, kiểm bản trùng và dung lượng → lưu asset → tăng revision văn bản. Tên và nội dung giống nhau trả asset cũ, không làm cũ chỉ mục.

**Ảnh:** biên HTTP chặn quá 5 MiB cộng phần bọc multipart → service kiểm số byte thật và tiêu đề → process riêng decode, kiểm kích thước/định dạng/frame → xoay theo EXIF, làm nền trắng nếu trong suốt, thu nhỏ và bỏ metadata → lưu JPEG chuẩn hóa → tăng revision ảnh. Đường dẫn/tên file người gửi không được dùng làm đường dẫn trên máy. Hash ảnh tính trên JPEG đã chuẩn hóa, tên ảnh không làm thay đổi vector.

Ảnh nguồn thô không được lưu lâu dài. Ảnh preview và ảnh đưa vào CLIP đều xuất phát từ cùng JPEG lưu trong database. CLIP tiếp tục resize/crop theo cấu hình của model; preview đầy đủ không có nghĩa model quan sát mọi chi tiết ở độ phân giải gốc.

## 4. Tạo chỉ mục nguyên tử

1. Lấy snapshot tài nguyên và revision của đúng owner/loại dữ liệu trong transaction ngắn.
2. Đóng transaction, chạy worker model; không giữ khóa SQLite khi inference.
3. Worker trả vector kèm `asset_id` và đoạn nguồn. Không tải mạng.
4. Mở transaction ghi `BEGIN IMMEDIATE`, kiểm revision vẫn khớp.
5. Kiểm đủ tập asset, đúng chiều, hữu hạn và khác vector 0. Xóa vector cũ, ghi vector mới, cập nhật indexed_revision/fingerprint/time, rồi commit.

Lỗi ở bất kỳ bước ghi nào rollback cả transaction. Chỉ mục trước đó không bị thay một nửa. Nếu dữ liệu đã đổi, trả `409 revision_conflict`; người dùng tải lại rồi tạo chỉ mục mới. Lần tạo lại cùng dữ liệu/model dùng cùng fingerprint; thay recipe phải tăng mã phiên bản recipe.

## 5. Một lượt tìm kiếm

Lấy snapshot chỉ mục của phiên → kiểm có dữ liệu/model và `indexed_revision == revision`, fingerprint khớp model → tạo query vector (hoặc lấy vector ảnh nguồn) → cosine với mọi vector ứng viên → loại ảnh nguồn khi tìm tương tự → lọc ngưỡng → gộp theo asset bằng điểm đoạn lớn nhất → sắp giảm dần, tie-break bằng asset ID → lấy top-k → kiểm lại revision/fingerprint → trả kết quả và metadata luồng.

Không dùng softmax trên tập ảnh rồi gọi đó là confidence. Thêm ảnh mới có thể thay top-k nhưng không cần biến điểm cosine thành một phân phối xác suất. Mỗi kết quả văn bản chứa chính đoạn đã được mã hóa, có thể mở toàn bộ body để kiểm ngữ cảnh.

## 6. Schema và vòng đời dữ liệu

| Bảng | Dữ liệu chính | Ràng buộc |
| --- | --- | --- |
| `collections` | owner, kind, revision, indexed_revision, fingerprint, indexed_at | Khóa ghép owner + kind |
| `assets` | ID, owner, kind, title, body/JPEG, hash, created_at | Unique owner + kind + hash |
| `embeddings` | asset_id, snippet, vector float32 | FK asset, xóa cascade |

Vector được lưu dạng byte float32 little-endian, đọc bằng NumPy; không dùng pickle cho dữ liệu tải lên. Model dimension/fingerprint nằm ở collection; đây là một chỉ mục hiện hành cho mỗi loại, chưa lưu các thế hệ cũ hay lịch sử tìm kiếm.

Xóa cần revision hiện tại, xóa asset và vector liên quan rồi tăng revision. Chỉ mục còn lại được đánh dấu cũ vì snapshot thư viện đã đổi. Dataset mẫu thêm idempotent theo từng tài nguyên; nếu dừng giữa chừng có thể thêm lại an toàn, không phải một transaction bao trùm toàn bộ bộ mẫu.

## 7. Biên truy cập và trạng thái UI

Cookie ngẫu nhiên HttpOnly/SameSite Strict, backend băm token thành owner. Mọi truy vấn asset/vector đều lọc owner ở repository; request không có trường để tự chọn owner. Hai trình duyệt/phiên không mở được nguồn của nhau. Cookie local dùng HTTP, `Secure=false`; đây chưa thay thế xác thực/tài khoản production.

Host và Origin được giới hạn loopback/cổng cấu hình. Giới hạn body áp dụng cả khi không có Content-Length. Log HTTP chỉ có request ID, route, status, duration; log lỗi worker có mã/loại lỗi, không ghi nội dung, ảnh hay cookie.

UI khóa thao tác xung đột trong lúc chờ; bỏ kết quả cũ khi đổi cách tìm, sửa thư viện hoặc tìm thất bại. Lỗi lưu hiển thị ngay trong dialog và giữ bản nháp; đóng bản nháp cần xác nhận. Tải lại kiểm revision để bỏ kết quả không còn hợp lệ. Không polling tự động; thay đổi ở tab khác được phát hiện khi tải lại hoặc gọi backend.

## 8. Đường mở rộng sau khi hiểu bản này

Đối với tập dữ liệu lớn: tách job tạo chỉ mục, giữ model trong worker lâu dài, quản lý quota/auth, đánh giá retrieval, rồi cân nhắc vector database/ANN, hybrid search và reranker. Khi đổi index sang ANN, cần đo cả tốc độ và recall so với cách duyệt chính xác hiện tại. Không thêm hạ tầng vào repo này ở bước học hiện tại.
