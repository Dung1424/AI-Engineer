# Repo 04 · Mây Lens — Phân loại và duyệt ảnh

Bạn tải một bức ảnh, xem model gợi ý ảnh có gì, xem các tín hiệu chất lượng rồi đưa ra quyết định duyệt/từ chối với lý do. Đây là repo để học **phục vụ model ảnh và xây vòng kiểm duyệt có người quyết định**, chạy local với Python/PyTorch và Vue.

**Mở ứng dụng:** [Giao diện local](http://127.0.0.1:5178/) · [API và schema](http://127.0.0.1:8013/api/docs). Hai địa chỉ chỉ hoạt động khi server đang chạy.

## Ba việc cần phân biệt từ đầu

| Việc | Triển khai hiện tại | Kết quả có nghĩa gì? |
| --- | --- | --- |
| Phân loại nội dung ảnh | MobileNetV3 Small, ImageNet-1K pretrained, PyTorch CPU | Top 5 lớp cùng điểm softmax; có thể đoán sai |
| Kiểm tra chất lượng | Kích thước, độ sáng và biến thiên biên ảnh xám | Tín hiệu ảnh tối/sáng mạnh/nhỏ/ít chi tiết, không phải model phát hiện vi phạm |
| Kiểm duyệt | Người dùng xem ảnh, tín hiệu và lưu quyết định | Quyết định có lý do, lịch sử và revision; không tự duyệt bằng nhãn ImageNet |

Có adapter **NSFW hai lớp** tùy chọn, mặc định tắt và chưa chạy model thật trong lần kiểm này. Thiếu model luôn hiện **Chưa đánh giá nội dung nhạy cảm**, không bị hiểu thành ảnh an toàn. Xem [MODEL_SETUP.md](docs/MODEL_SETUP.md).

## Cài một lần

Cần Python 3.9–3.13 và Node từ 22.12. Môi trường thực tế đã kiểm: Python 3.9.6/macOS arm64. Torch 2.7.1, torchvision 0.22.1; wheel phải phù hợp Python/OS khi dùng môi trường khác.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install -e '.[dev]'
cp -n .env.example .env
image-review init-db
image-review prepare-model
```

`prepare-model` chủ động tải khoảng 10 MB trọng số từ nguồn chính thức PyTorch, kiểm SHA-256 rồi lưu vào `backend/runtime/classifier`. Không tải model trong request người dùng, không đưa model vào Git. Nếu chưa chuẩn bị trọng số, app vẫn đo chất lượng và cho người duyệt nhưng không bịa nhãn/điểm phân loại.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation/frontend
npm ci
```

## Chạy mỗi buổi học

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation
python3 scripts/dev.py
```

API dùng **8013**, Vue dùng **5178**, SQLite riêng tại `backend/runtime/lens.sqlite3`. Nhấn Ctrl+C để dừng các process của phiên này. Nếu cổng bận, script báo lỗi và không tắt process khác. Chưa thêm Docker hoặc hạ tầng.

Nếu cổng mặc định đang bận, có thể chạy một cặp cổng trống khác:

```bash
python3 scripts/dev.py --api-port 8113 --web-port 5278
```

Giao diện khi đó ở `http://127.0.0.1:5278/`, API ở `http://127.0.0.1:8113/api/docs`. Script ghép proxy và Origin đúng cặp cổng, vẫn chỉ bind loopback và dùng cùng database/model của repo. Không tự tìm rồi dừng process đang chiếm cổng.

## Thử trong 5 phút

1. Chọn **Cận cảnh một bông hoa**. App đọc ảnh thật, chuẩn hóa rồi chạy model; trạng thái ban đầu luôn **Chờ duyệt**.
2. Xem đủ top 5. Với môi trường đã kiểm, model đoán nhãn đầu là **atisô**, không khớp bông hoa trong ảnh. Giữ nguyên kết quả này để thấy vì sao cần đối chiếu.
3. Mở **Quyết định**, chọn Duyệt/Từ chối/Cần xem thêm, nhập nhãn bạn xác nhận nếu cần và một lý do có nội dung. Đánh dấu đã xem ảnh/phạm vi model rồi lưu.
4. Mở **Lịch sử** để thấy trạng thái trước/sau và lý do. Bấm một lần phân tích để xem snapshot kết quả cũ.
5. Chọn **Khi ảnh thiếu sáng** hoặc **Khi ảnh ít chi tiết**; so sánh tín hiệu chất lượng và nhãn model. Nhãn dễ đổi khi ảnh bị biến dạng.

Nút **Phân tích lại** chạy trên cùng bytes ảnh JPEG đã lưu, tạo snapshot mới và đưa ảnh về Chờ duyệt. Quyết định cũ và kết quả model cũ không bị xóa. Tải lại trang vẫn có kho/lịch sử trong cùng phiên.

## Luồng chạy cụ thể

Bạn tải JPEG/PNG/WebP → kiểm dung lượng và giải mã ảnh trong worker → xoay theo EXIF, bỏ metadata, ghép nền trắng cho alpha và thu cạnh dài tối đa 2560px → lưu JPEG canonical tạm → đo chất lượng và chạy model trên chính ảnh đó → policy tạo tín hiệu → transaction lưu ảnh, snapshot và lịch sử đầu tiên → Vue hiển thị → bạn duyệt kèm lý do → transaction kiểm revision và lưu quyết định.

Đây là **inference bằng model có sẵn**, chưa train lại model. Không có nhận diện danh tính/khuôn mặt, phát hiện mọi vật thể bằng bounding box, tìm ảnh tương tự hoặc sinh caption. Nhãn ImageNet là phân loại toàn ảnh trong 1.000 lớp cố định; ảnh ngoài phân phối vẫn bị model gán các nhãn trong bộ đó.

## Các lớp code

| Thư mục | Trách nhiệm |
| --- | --- |
| `backend/src/image_review/api` | HTTP, schema, cookie phiên và giới hạn request |
| `backend/src/image_review/services` | Điều phối upload, worker, phân tích lại, review và export |
| `backend/src/image_review/providers` | Xử lý ảnh, MobileNetV3, adapter safety và fingerprint bundle |
| `backend/src/image_review/domain` | Schema và policy biến tín hiệu thành đề xuất xem lại |
| `backend/src/image_review/repositories` | SQLAlchemy, owner scope, revision, snapshot và transaction |
| `backend/migrations` | Schema Alembic, chạy trước server |
| `frontend/src/services` | HTTP client duy nhất |
| `frontend/src/composables` | Kho ảnh, bản nháp quyết định và xử lý xung đột |
| `frontend/src/components` | Gallery, inspector, phân tích, form duyệt, lịch sử, upload |

Bắt đầu từ [READING_GUIDE.md](docs/READING_GUIDE.md), sau đó xem [ARCHITECTURE.md](docs/ARCHITECTURE.md) và [API.md](docs/API.md).

## Kiểm tra và đánh giá

Trong `backend`, với `.venv` đã kích hoạt:

```bash
python -m pytest -q
python -m ruff check src tests migrations ../scripts
python -m ruff format --check src tests migrations ../scripts
python -m pip check
```

Trong `frontend`:

```bash
npm test
npm run build
```

Tại thư mục repo:

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Báo cáo giữ nguyên dự đoán của 4 ảnh tại `backend/runtime/evaluation.json`. **Pipeline đạt 4/4 không có nghĩa phân loại đúng 100%**. Kết quả và cách đánh giá nằm ở [EVALUATION.md](docs/EVALUATION.md); môi trường đã chạy ở [ENVIRONMENT.md](docs/ENVIRONMENT.md).

## Giới hạn local và dữ liệu

Nhận ảnh tĩnh JPEG/PNG/WebP tối đa **5 MiB, 20 triệu điểm ảnh**, mỗi cạnh tối đa 20.000px. Giữ tối đa **60 ảnh/phiên, 100 thay đổi/ảnh**. Worker xử lý một ảnh/lần trong một process API, timeout mặc định 45 giây. Request chờ xử lý, chưa có background queue. Process riêng/giới hạn input chưa phải sandbox có trần RAM cứng.

DB lưu **JPEG đã chuẩn hóa**, không giữ raw file upload/EXIF. SHA-256 của raw bytes dùng chống tải trùng trong phiên. Tải lại cùng bytes trả bản đã có và giữ quyết định cũ; muốn chạy model mới dùng Phân tích lại. Preview hiển thị ảnh chuẩn hóa nên không thể tải lại nguyên file gốc đã gửi từ DB.

Cookie HttpOnly/SameSite Strict phân vùng kho ẩn danh, chưa có tài khoản/RBAC. Đổi hostname hoặc mất cookie có thể mở kho khác. Xóa ảnh sẽ xóa bytes, snapshot và lịch sử, chưa có thùng rác; JSON đã tải về không bị xóa theo. Export cho phép cả ảnh chờ duyệt, có trạng thái rõ ràng, không phải chứng nhận ảnh an toàn.

Ảnh mẫu và giấy phép được ghi trong [backend/data/README.md](backend/data/README.md). Để phục vụ người dùng thực cần quyền truy cập, policy nội dung rõ ràng, dữ liệu đánh giá đại diện, worker/resource isolation và chính sách lưu/xóa phù hợp. Repo hiện tập trung code chia lớp và luồng local dễ học.
