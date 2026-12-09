# Môi trường và kết quả đã kiểm

Ngày 08/12/2026, macOS arm64, Python 3.9.6, Node 26.0.0/npm 11.12.1. Venv riêng; backend 8013, Vue 5178, SQLite riêng. Không dùng Docker/hạ tầng hay model/database của các repo trước.

| Phần | Kết quả |
| --- | --- |
| Model phân loại thật | Tải từ PyTorch, đúng full SHA-256, chạy CPU thành công trên 4 ảnh mẫu |
| PyTorch | 2.7.1, torchvision 0.22.1, Pillow 11.3.0, NumPy 2.0.2 |
| Backend | 27 test đạt, gồm smoke test model thật; Ruff check/format và pip check đạt |
| Frontend | 8 test đạt, TypeScript và Vite build đạt |
| Đánh giá pipeline | 4/4 ảnh chạy model và policy như mong đợi; nhãn sai vẫn được giữ, không phải accuracy 100% |
| UI | Đã mở ảnh thật, thấy top 5, cảnh báo chưa đánh giá safety, nhập nhãn/lý do và lưu quyết định |
| Lịch sử và tải lại | Quyết định còn sau restart/reload; mở được snapshot phân tích cũ mà không thay đổi quyết định |
| Mobile | Kiểm ở 390×844: không tràn ngang, mở chi tiết tự cuộn đúng vị trí, lịch sử/snapshot dùng được |
| Chạy ở cổng khác | Đã chạy API 8113/Vue 5278, nạp thêm ảnh kiến trúc thành công qua proxy/Origin của phiên; ảnh và quyết định cũ vẫn còn |
| Khung desktop bản cuối | Đã kiểm CSS mới, nội dung cuộn trong khung và hàng nút thao tác nằm trong viewport |
| Model NSFW thật | Chưa cài/chạy; mặc định safety tắt. Adapter và script chuẩn bị bundle có trong code |

Snapshot dependency tại `backend/requirements-verified-py39.txt`; frontend dùng `package-lock.json`. Model tại `backend/runtime/classifier`, không commit cùng code. Lần kiểm này chỉ dùng CPU; chưa benchmark MPS/GPU hoặc nhiều worker.

Không có đánh giá độ chính xác phân loại trên kho ảnh người dùng hoặc nội dung vi phạm. Các ngưỡng chất lượng và NSFW là minh họa policy; cần hiệu chỉnh theo dữ liệu đại diện trước khi dùng thực tế. Chi tiết kết quả model ở [EVALUATION.md](EVALUATION.md).
