# Kiến trúc và luồng repo 04

Ứng dụng giữ riêng **kết quả model**, **tín hiệu theo quy tắc** và **quyết định người duyệt**. Không có đường code tự đổi trạng thái ảnh thành approved chỉ vì model nhận ra một nhãn hoặc điểm NSFW thấp.

## Các lớp phối hợp

```mermaid
flowchart TD
    UI["Vue components"] --> STATE["useImages: kho và bản nháp"]
    STATE --> API["API client và FastAPI"]
    API --> SERVICE["ImageService"]
    SERVICE --> WORKER["AnalysisService và subprocess"]
    WORKER --> PROVIDERS["Chuẩn hóa, classifier, safety"]
    PROVIDERS --> POLICY["Domain policy và snapshot"]
    SERVICE --> REPO["ImageRepository"]
    REPO --> DB["SQLite: ảnh, analyses, events"]
```

`main.py` lắp dependencies; route không tính toán tensor hoặc viết SQL. Provider chuyển ảnh thành kết quả có kiểu dữ liệu; domain quyết định tín hiệu nào cần hiện. Service điều phối, repository giữ ranh giới transaction và owner. Frontend hiển thị kết quả server, không tự quyết policy từ phần trăm trên UI.

## Luồng 1 — thêm và phân tích ảnh

1. Middleware kiểm host local, Origin request ghi và body. Route chỉ đọc tối đa 5 MiB + 1 byte từ UploadFile.
2. Service kiểm file size, chuẩn hóa tên hiển thị và tính hash raw bytes. Nếu owner đã có hash đó, trả ảnh hiện hành, không làm mất quyết định đã lưu.
3. AnalysisService giữ một slot trong process API, ghi file tạm bằng tên do server tạo, gọi worker bằng danh sách argv, không nhận URL/lệnh/model path từ upload.
4. Pillow nhận dạng format thật, từ chối ảnh động/multi-frame và ảnh quá lớn. Ảnh xoay theo EXIF, alpha ghép nền trắng, thu nhỏ cạnh dài tối đa 2560px, encode JPEG mới không EXIF.
5. Tất cả phép đo và model dùng chính ảnh JPEG canonical sẽ lưu/hiển thị. Grayscale thumbnail tối đa 512px dùng cho phép đo sáng/biên; MobileNet dùng preprocess gắn với trọng số ImageNet-1K.
6. Classifier chỉ đọc bundle local đúng SHA-256, `torch.load(weights_only=True)`, `eval()` và `inference_mode()`. Model ở CPU, hai thread; lấy softmax trên 1.000 lớp rồi top 5, không chuẩn hóa lại top 5 thành 100%.
7. Adapter safety mặc định không chạy. Khi được bật, cần bundle safetensors có manifest, commit và schema normal/nsfw đúng; chỉ load local, không remote code. Lỗi/thiếu model cho điểm null, không cho 0 để giả thành an toàn.
8. Policy tạo danh sách tín hiệu, recommendation và snapshot chứa model/fingerprint, số đo, điểm, ngưỡng và thời gian. Trạng thái nghiệp vụ ban đầu luôn pending.
9. Repository mở `BEGIN IMMEDIATE`, kiểm lại trùng và quota rồi lưu ảnh + analysis + event trong cùng giao dịch. Inference không giữ transaction DB.

Nếu worker timeout hoặc ảnh không giải mã được, chưa có ảnh nào được commit. Nếu classifier thiếu/lỗi, số đo chất lượng vẫn có thể được lưu với `classification.status` tương ứng và predictions trống; UI không dựng kết quả mẫu.

## Luồng 2 — đưa ra quyết định

```mermaid
stateDiagram-v2
    [*] --> pending: Phân tích ảnh
    pending --> approved: Người duyệt xem và ghi lý do
    pending --> rejected: Người duyệt từ chối có lý do
    approved --> rejected: Đổi quyết định và giữ lịch sử
    rejected --> approved: Xem lại và ghi lý do mới
    approved --> pending: Phân tích lại hoặc giữ chờ
    rejected --> pending: Phân tích lại hoặc giữ chờ
    pending --> pending: Phân tích lại
```

UI lưu draft tách với ảnh server. Chọn radio chưa gửi request; bấm Lưu mới gửi decision, reason, category, inspected và revision. Backend yêu cầu xác nhận đã xem và lý do tối thiểu 5 ký tự có nội dung. Đây là xác nhận trong workflow, không chứng minh con người đã thật sự xem hoặc danh tính người duyệt.

Người duyệt có thể quyết định khác recommendation, nhưng phải ghi lý do. Chưa có RBAC; mọi thao tác trong kho ẩn danh cùng phiên có cùng quyền. Category do người dùng xác nhận độc lập với nhãn model: sửa thành “Hoa” không sửa lớp `artichoke` trong snapshot model.

## Phân tích lại và tranh chấp giữa các cửa sổ

Service đọc ảnh/revision và chạy inference trên **nguyên bytes JPEG canonical đã lưu**, không encode JPEG lại. Sau khi worker hoàn tất, repository kiểm lại revision trong transaction ghi. Nếu cửa sổ khác đã duyệt/xóa ảnh trong lúc chờ, không commit kết quả lỗi thời.

Phân tích lại thành công tạo một `analyses` row mới, tăng revision, đưa trạng thái về pending và xóa lý do hiện hành; category người dùng đặt vẫn giữ. Kết quả model/lý do/trạng thái cũ còn trong snapshot và event. Không tự suy ra quyết định cũ còn đúng với kết quả mới.

Hai cửa sổ cùng revision N: chỉ một writer lưu thành N+1; writer còn lại nhận 409. UI giữ draft khi xung đột; “Tải bản mới” yêu cầu xác nhận bỏ draft, không tự ghép các quyết định khác nhau.

## Database

| Bảng | Dữ liệu |
| --- | --- |
| `images` | Owner hash, raw source hash, tên hiển thị, JPEG canonical, trạng thái/revision/category/reason hiện tại |
| `analyses` | Snapshot JSON bất biến của mỗi lần phân tích, gắn image_id |
| `review_events` | Action, revision, analysis_id và before/after của quyết định |

Mọi detail/preview/export/snapshot đi qua kiểm owner. Khóa ngoại bật trong SQLite; xóa ảnh cascade cả analyses và events. Snapshot/trace trong DB giúp lần theo code, chưa là audit log chống người có quyền vào máy chỉnh dữ liệu.

## Tín hiệu không phải ground truth

Độ sáng là mean mức xám; contrast là độ lệch chuẩn; sharpness là variance Laplacian bốn láng giềng trên thumbnail. Nền trời phẳng hoặc ảnh tối giản có thể ít biên dù không mờ. Ngưỡng trong `local-v1` là tham khảo để học, chưa hiệu chỉnh theo camera/nội dung của bạn.

MobileNet chỉ phân loại toàn ảnh; crop trung tâm có thể bỏ chủ thể ngoài mép. Điểm softmax cao trên ảnh lạ vẫn có thể sai. NSFW hai lớp cũng không bao phủ bạo lực, nội dung thù ghét, bản quyền hay mọi loại vi phạm. Không sử dụng “không có cờ” làm bằng chứng ảnh phù hợp mọi chính sách.

## Ranh giới local

Cookie ngẫu nhiên HttpOnly/SameSite Strict được hash để làm owner; chưa có đăng nhập, ACL hoặc đa tenant. Không lưu EXIF/raw upload, nhưng ảnh canonical và quyết định vẫn có thể là dữ liệu riêng tư. Preview không cache và được scope theo cookie; script chỉ bind loopback.

Worker có timeout/input limits, một inference mỗi process API. Chưa có queue, cứng hóa sandbox RAM/CPU, cancellation job bền vững, chống request quyết định trùng bằng idempotency key, rate limit phân tán hoặc dashboard vận hành. Request lặp stale revision sẽ 409; không coi đó là cơ chế retry hoàn chỉnh. Các phần cần triển khai tiếp phụ thuộc sản phẩm thực tế, chưa thêm hạ tầng ở repo này.
