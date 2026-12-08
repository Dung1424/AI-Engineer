# Môi trường đã kiểm ngày 08/12/2026

Máy local macOS arm64, Python 3.9.6, Node 26.0.0, npm 11.12.1. Repo có venv riêng, API 8012, frontend 5177 và SQLite riêng. Không dùng Docker, database/model của repo trước hoặc API key.

| Phần | Kết quả đã kiểm |
| --- | --- |
| Backend baseline | 31 kiểm thử đạt, Ruff check/format đạt |
| Frontend | 7 kiểm thử đạt, TypeScript và Vite build đạt |
| Parser thật | PDF có chữ, trang không có chữ, file sai định dạng và ảnh PNG khi OCR tắt |
| Luồng giao diện | Mở hóa đơn mẫu, tô sáng nguồn, đối chiếu 9 trường, lưu, xác nhận và xuất JSON được mở khóa |
| Màn hình nhỏ | Kiểm ở 390×844, không tràn ngang; bấm nguồn tự cuộn đến phần văn bản và tô sáng đúng đoạn |
| Tình huống sai lệch | Mẫu hóa đơn có tổng tiền sai hiện lỗi và nút xác nhận bị chặn |
| Regression trích trường | 8/8 tình huống giả lập đạt; không phải benchmark OCR/tài liệu thực |
| PaddleOCR library | Cài được PaddleOCR 3.3.3, PaddlePaddle CPU 3.2.2, PaddleX 3.3.13, pypdfium2 4.30.0 trên arm64 |
| OCR model thật | **Chưa kiểm được**: `prepare-ocr` không kết nối được Hugging Face/ModelScope/AIStudio/BOS để tải model; chưa có bundle local |

Mặc định OCR vẫn tắt. Cài dependency thành công không đồng nghĩa model đã có hoặc inference chạy đúng. Python hệ thống dùng LibreSSL và thư viện urllib3 cũng có cảnh báo tương thích; chưa kết luận đây là nguyên nhân duy nhất của lỗi kết nối. Không tắt SSL verification hoặc bỏ kiểm chứng model để lách lỗi này.

Snapshot dependency baseline nằm ở `backend/requirements-baseline-py39.txt`; snapshot sau cài OCR ở `backend/requirements-ocr-py39.txt`. Các snapshot phục vụ tái lập môi trường đã kiểm, không phải cam kết mọi OS/Python khác sẽ giống nhau. Frontend có `package-lock.json`; `node_modules`, runtime, DB, model và cache không đưa vào Git.

Xem [EVALUATION.md](EVALUATION.md) để phân biệt test phần mềm, regression giả lập và chất lượng tài liệu thực. Hướng dẫn chuẩn bị model ở [OCR_SETUP.md](OCR_SETUP.md).
