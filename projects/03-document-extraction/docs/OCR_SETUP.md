# Bật PaddleOCR trên máy local

OCR chỉ cần cho PNG/JPEG hoặc trang PDF không trích được chữ. PDF đã có chữ dùng pypdf để giữ dữ liệu gốc, không OCR lại mọi trang. Repo không bật OCR mặc định; ba fixture TXT và toàn bộ quy trình đối chiếu chạy được trước khi cài model.

## Môi trường và cài đặt

Thực hiện trong `projects/03-document-extraction/backend` và kích hoạt `.venv`:

```bash
source .venv/bin/activate
python -m pip install -e '.[ocr]'
document-intake prepare-ocr
```

Extra dùng PaddleOCR 3.3.x, PaddlePaddle CPU 3.2.x và pypdfium2 4.x để render trang scan. Các wheel phụ thuộc Python/OS/kiến trúc. Không cài bản CUDA trên Mac M1. Trạng thái cài/chạy được trên máy hiện tại nằm ở [ENVIRONMENT.md](ENVIRONMENT.md).

`prepare-ocr` khởi tạo model `PP-OCRv3`, ngôn ngữ theo cấu hình mặc định `vi`; tắt xoay/uốn trang và dùng CPU. Lần đầu có thể tải model từ nhà cung cấp. Cache PaddleX được chuyển về `backend/runtime/paddlex`, marker chuẩn bị ở `runtime/ocr-ready.json`. Không commit các thư mục model/cache.

Sau khi chuẩn bị thành công, đặt trong `.env`:

```dotenv
INTAKE_OCR_ENABLED=true
INTAKE_OCR_LANGUAGE=vi
INTAKE_PARSE_TIMEOUT_SECONDS=90
```

Khởi động lại `scripts/dev.py`. Chọn ảnh rõ trong giao diện; nếu thiếu model, lỗi thư viện, timeout hoặc không đọc được trang, app báo lỗi thay vì lưu kết quả từng phần. Bật cấu hình/marker không phải chứng nhận độ chính xác model. Nếu thay ngôn ngữ hoặc xóa cache, chuẩn bị lại model trước khi dùng.

## Kiểm chứng bằng ảnh của chính bạn

1. Dùng ảnh in rõ, thẳng, dưới 12 triệu điểm ảnh; nhãn và giá trị nên nằm cùng dòng.
2. So từng dòng trong Văn bản nguồn với ảnh gốc. Kiểm các lỗi nhầm `0/O`, `1/I`, dấu tiền và dấu ngày.
3. Chọn từng nguồn của trường để xem kết quả OCR đã được map sang dữ liệu thế nào.
4. Thử ảnh mờ, xoay hoặc nhiều cột rồi ghi lại trường thiếu/sai. Không đánh giá chỉ bằng một ảnh sạch.
5. Kiểm tổng và ngày rồi mới xác nhận. Điểm OCR thấp tạo cảnh báo; điểm cao không chứng minh trường trích đúng ý nghĩa.

Pipeline OCR đọc text theo dòng, không parse bảng hoặc giải nghĩa hợp đồng. Nếu OCR tách nhãn và giá trị ra nhiều dòng/ô, baseline theo nhãn có thể không lấy được trường dù chữ đã nhận dạng. Cần một bước layout/field model hoặc adapter LLM có schema và nguồn để mở rộng; không thay bằng regex dài không kiểm chứng.

Model và dependency nặng là tùy chọn. Nếu chỉ muốn học kiến trúc trước, giữ OCR tắt và dùng PDF có chữ. Xem tài liệu gốc trong [SOURCES.md](SOURCES.md).
