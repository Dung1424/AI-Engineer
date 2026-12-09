# Repo 06 — Hệ thống gợi ý có giải thích

**Mục tiêu:** không cần nhập câu tìm; từ những bài bạn mở hoặc yêu thích, hệ thống đề xuất tài nguyên tiếp theo và cho xem cách tính điểm. Có catalog, hồ sơ riêng theo phiên, lưu SQLite, giao diện Vue và model pandas/scikit-learn chạy local.

Ví dụ: thử hồ sơ **Khám phá thị giác máy tính**, rồi chuyển giữa **Theo nội dung**, **Theo cộng đồng**, **Kết hợp** và **Phổ biến**. Bạn sẽ thấy cùng một hồ sơ có thể nhận thứ hạng khác nhau, vì các phương pháp dựa trên bằng chứng khác nhau.

## 1. Học gì và đọc theo thứ tự nào?

| Bước | Tài liệu | Điều cần hiểu |
| --- | --- | --- |
| 1 | [Bản chất hệ thống gợi ý](docs/LEARNING_GUIDE.md) | Hồ sơ, content-based, collaborative, cold-start, điểm và trọng số |
| 2 | Chạy thử theo phần bên dưới | Quan sát tín hiệu làm đổi thứ hạng |
| 3 | [Kiến trúc và luồng](docs/ARCHITECTURE.md) | Build offline khác serving online; các lớp và transaction |
| 4 | [Thứ tự đọc code](docs/CODE_WALKTHROUGH.md) | Theo một lần bấm Yêu thích qua từng file |
| 5 | [Đánh giá](docs/EVALUATION.md) | Chia thời gian, Hit/Recall/MRR/Coverage và đọc kết quả không thiên vị |

## 2. Chạy trên máy

Đã kiểm ngày **09/12/2026** trên macOS arm64, Python **3.9.6**, Node **26.0.0**, CPU. Node cần từ **22.12**. Repo có môi trường, database và cổng riêng; không cần API key hay tải model neural.

### Bước A — Cài backend

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/06-recommendation-system/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements-lock.txt
python -m pip install -e '.[dev]' --no-deps
```

Lock ghi môi trường Python 3.9/macOS arm64 đã kiểm. Với môi trường khác, tạo `.venv` riêng, cài `python -m pip install -e '.[dev]'` rồi chạy kiểm thử; không coi đó là cấu hình đã xác nhận trước.

### Bước B — Cài giao diện

```bash
cd ../frontend
npm ci
```

### Bước C — Mở ứng dụng

```bash
cd ..
python3 scripts/dev.py
```

- **Giao diện:** http://127.0.0.1:5180/
- **API:** http://127.0.0.1:8015/api/docs
- `Ctrl+C` dừng các server do script tạo.

Script áp dụng migration, build model từ dữ liệu mẫu, rồi mở API và frontend. Nếu cổng bận, script báo lỗi, không tắt process khác. Có thể chọn cổng khác:

```bash
python3 scripts/dev.py --api-port 8115 --web-port 5280
```

Nếu chạy riêng API, cần chạy hai lệnh sau từ `backend/` trước:

```bash
.venv/bin/recommendation init-db
.venv/bin/recommendation build-model
```

Sau khi build lại, khởi động lại API để nạp artifact mới. Cấu hình tùy chọn nằm trong `.env.example`.

## 3. Thử một vòng trong 5 phút

1. Mở ứng dụng ở phiên mới: chưa có lịch sử nên cách gợi ý cá nhân hóa chuyển sang **Phổ biến** và hiển thị rõ thông báo.
2. Bấm hồ sơ mẫu **Khám phá thị giác máy tính**: thêm một mục yêu thích và một lượt xem vào hồ sơ hiện tại. Đây là thêm tín hiệu, không thay thế toàn bộ hồ sơ.
3. Chọn **Theo nội dung**. Mở phần lý do của một thẻ để xem điểm thô, trọng số và đóng góp. Nguồn nội dung chỉ ra tài nguyên nào trong hồ sơ đóng góp nhiều nhất.
4. Bấm **Đọc thử**, rồi **Yêu thích bài này**. Đọc và thích là hai tín hiệu riêng; mục đã thích luôn được loại khỏi danh sách đề xuất tiếp theo.
5. Ẩn một mục, mở **Sở thích & hoạt động**, bấm **Hiện lại**. Trạng thái hiện hành và nhật ký thao tác được lưu riêng.
6. Bỏ chọn **Bỏ mục đã xem** để cho phép gợi ý lại bài đã mở; mục đang thích hoặc đang ẩn vẫn bị loại.
7. Vào **Khám phá tất cả** để xem cả mục chưa có lịch sử cộng đồng, tìm không dấu hoặc chọn chủ đề. Catalog hiển thị cả các mục đang ẩn/thích để quản lý.
8. Mở **Một lượt gợi ý đã đi qua đâu?** để xem revision, ứng viên, tín hiệu và trọng số thực tế của lượt tính.

Trên mobile, nút **Thử hồ sơ mẫu** dẫn nhanh tới khu vực hồ sơ; áp dụng mẫu sẽ quay về phần gợi ý. Reload trang giữ lịch sử nhờ cookie và SQLite. Đổi `127.0.0.1` sang `localhost`, xóa cookie hoặc dùng trình duyệt khác sẽ mở phiên khác.

## 4. Những gì đã triển khai

| Phần | Cách làm |
| --- | --- |
| Nội dung | TF-IDF tiêu đề, mô tả, chủ đề và nhãn; trung bình tương đồng theo trọng số hồ sơ |
| Cộng đồng | Item–item cosine trên tương tác mẫu; giảm điểm khi ít đồng tương tác |
| Phổ biến | Số hồ sơ mẫu tương tác duy nhất với mỗi tài nguyên, chuẩn hóa theo giá trị lớn nhất |
| Kết hợp | Chính sách trọng số 0,55 / 0,35 / 0,10; bỏ kênh không có tín hiệu và chuẩn hóa lại |
| Phản hồi | Xem, thích/bỏ thích, ẩn/hiện lại, kịch bản mẫu, đặt lại hồ sơ |
| Backend | FastAPI → service → domain/provider/repository; SQLAlchemy và Alembic |
| Frontend | Vue 3 + TypeScript; API client, composable, thẻ, màn đọc và lịch sử riêng |
| Độ nhất quán | Owner theo phiên, revision, idempotency key và kiểm lại snapshot sau khi tính |

**24 tài nguyên, 72 hồ sơ cộng đồng, 480 sự kiện đều là dữ liệu mô phỏng tự tạo.** Chỉ 348 sự kiện trước mốc 01/02/2026 được dùng build model; 132 sự kiện tương lai để đánh giá. Tương tác của bạn trên UI chỉ cập nhật hồ sơ riêng, không tự cộng vào ma trận cộng đồng. Xem [Dữ liệu và recipe](docs/DATA_AND_MODEL.md).

## 5. Kiểm tra và kết quả

Từ thư mục repo:

```bash
backend/.venv/bin/pytest backend/tests -q
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python scripts/evaluate.py
cd frontend
npm test
npm run build
```

Đánh giá dùng model fit từ dữ liệu trước mốc, cùng ứng viên và quy tắc lọc cho bốn phương pháp; không sửa hồ sơ UI. Báo cáo sinh tại `backend/runtime/evaluation_report.json`.

Trong bộ mô phỏng hiện tại, Recall@5 của **theo nội dung là 0,618**, bản **kết hợp là 0,306**. Trộn thêm tín hiệu không tự bảo đảm tốt hơn; trọng số, thang điểm và cold-item có ảnh hưởng rõ. Không suy các số này thành chất lượng trên người dùng thật. [Xem báo cáo đầy đủ](docs/EVALUATION.md).

## 6. Phạm vi bản local

Catalog cố định, tối đa 100 tài nguyên trong loader, dùng ma trận item–item đầy đủ nên chi phí tăng theo bình phương số item. Chưa có catalog CRUD hay tự học cộng đồng từ các phiên thật. Mỗi phiên nhận tối đa 1.000 thao tác mới; UI xem 40 thao tác gần nhất. Lượt xem đóng góp tối đa 3, thích thêm 4; ẩn làm tín hiệu đó bằng 0.

Đây là kiến trúc local áp dụng tách lớp, transaction và kiểm thử hành vi; chưa có tài khoản, xác thực production, job queue, A/B test, logging exposure, tối ưu đa dạng, giải thích nhân quả hoặc triển khai hạ tầng. Trọng số hybrid là chính sách cố định để học và so sánh, chưa được tối ưu trên dữ liệu nghiệp vụ.
