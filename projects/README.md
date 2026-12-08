# Các repo ứng dụng AI

Sau chặng 1–6, chuyển sang xây ứng dụng thực tế. Theo lựa chọn hiện tại, tạm dừng giáo trình chặng 7, tập trung từng repo có backend, giao diện, dữ liệu, kiểm thử và hướng dẫn đọc kiến trúc. Chạy local, chưa thêm Docker hoặc hạ tầng.

| Thứ tự | Repo / hướng ứng dụng | Công nghệ xử lý | Trạng thái |
| --- | --- | --- | --- |
| 01 | [customer-support-chatbot](01-customer-support-chatbot/README.md) | Python, Ollama, tool chính sách/đơn hàng | Đã triển khai bản local |
| 02 | [document-rag — Hỏi đáp tài liệu có nguồn](02-document-rag/README.md) | Python, TF-IDF; adapter E5 và Ollama; Vue 3 | Đã triển khai bản local, baseline chạy được |
| 03 | [document-extraction — Đọc hóa đơn/hợp đồng](03-document-extraction/README.md) | Python, pypdf, adapter PaddleOCR; Vue 3 | Đã triển khai local; OCR chưa có model để kiểm thực tế |
| 04 | Phân loại/kiểm duyệt ảnh | Python, PyTorch | Kế hoạch |
| 05 | Tìm kiếm văn bản/ảnh | Sentence Transformers, OpenCLIP | Kế hoạch |
| 06 | Hệ thống gợi ý | pandas, scikit-learn | Kế hoạch |
| 07 | Xử lý cuộc gọi | FFmpeg, Whisper, Ollama | Kế hoạch |
| 08 | Phân tích CSV và báo cáo | Go, Ollama; Eino khi mở rộng agent | Kế hoạch |
| 09 | Dự đoán/phát hiện bất thường | Python, scikit-learn | Kế hoạch |
| 10 | Agent thực hiện công việc | Python, LangGraph, Ollama | Kế hoạch |

Mỗi repo có folder riêng để sau này có thể tách thành repository độc lập. Danh sách kế hoạch chưa đồng nghĩa các repo đó đã có code. Tên code/file dùng tiếng Anh; mô tả và giao diện dùng tiếng Việt.

**Đang làm repo 03:** [Chạy thử và đọc code](03-document-extraction/README.md) · [Kiến trúc](03-document-extraction/docs/ARCHITECTURE.md) · [Đánh giá](03-document-extraction/docs/EVALUATION.md). Repo 03 dùng cổng 8012/5177, đọc tài liệu thành các trường có nguồn, kiểm tra, đối chiếu và xuất JSON; database riêng. PaddleOCR đã cài nhưng bước tải model chưa thành công trong môi trường đã kiểm.

Repo 01 dùng 8010/5174; repo 02 dùng 8011/5175; trang học dùng 5176. Model neural/LLM của repo 02 có adapter nhưng chưa được tải/chạy thật trong môi trường đã kiểm.
