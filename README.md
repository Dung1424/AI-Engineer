# Học AI Engineer từng chặng

Bắt đầu ở **[Chặng 1 Python và dữ liệu](01-python-and-data/README.md)**. Mỗi chặng có thư mục riêng, đánh số theo lộ trình 36 tuần trong bản Word.

## Lộ trình đang học

| Chặng | Thư mục | Tuần dự kiến |
| --- | --- | --- |
| 1 | [Python và dữ liệu](01-python-and-data/README.md) | 1–4 |
| 2 | [Toán phục vụ AI](02-math-for-ai/README.md) | 5–10, linh hoạt theo nền tảng |
| 3 | [Machine Learning](03-machine-learning/README.md) | 11–16 |
| 4 | [Deep Learning](04-deep-learning/README.md) | 17–22 |
| 5 | [LLM và RAG](05-llm-and-rag/README.md) | 23–28 |
| 6 | [Công cụ và workflow](06-tools-and-workflows/README.md) | 29–32 |
| Tiếp theo | [Các repo ứng dụng AI](projects/README.md) | Học lần lượt theo project |

Chặng 1–6 đã có bài đọc, ví dụ chạy được, bài tự làm, đáp án và bộ tự kiểm tra. Theo lựa chọn hiện tại, tạm dừng giáo trình chặng cuối để tập trung xây các repo ứng dụng, chạy local và có giao diện.

**Đang học [repo 02 — Hỏi đáp tài liệu có nguồn](projects/02-document-rag/README.md):** tải TXT/MD/PDF có chữ, lập chỉ mục, tìm kiếm, hỏi đáp và mở đoạn nguồn. Có baseline TF-IDF + trích đoạn chạy ngay, adapter E5/Ollama để cấu hình sau, backend FastAPI/SQLAlchemy/SQLite và giao diện Vue 3/TypeScript. Đọc [kiến trúc và luồng](projects/02-document-rag/docs/ARCHITECTURE.md), rồi [kết quả đánh giá](projects/02-document-rag/docs/EVALUATION.md).

[Repo 01 — Chatbot chăm sóc khách hàng](projects/01-customer-support-chatbot/README.md) đã có bản local với hội thoại, tool chính sách/đơn hàng, nguồn đối chiếu và ticket. Hai repo có môi trường, cổng và database riêng.

[Chặng 6 Tool và workflow](06-tools-and-workflows/README.md) có 32 bài, 64 câu luyện và project báo cáo có state/retry/chống trùng để ôn cơ chế điều phối trước khi làm agent ứng dụng.

[Chặng 5 LLM và RAG](05-llm-and-rag/README.md) có 32 bài, 64 câu luyện và project hỏi đáp tài liệu có nguồn để ôn gọi model, embeddings, truy xuất và đánh giá trước khi sang điều phối tool.

[Chặng 4 Deep Learning](04-deep-learning/README.md) có 40 bài, 80 câu luyện và project CNN/API để ôn tensor, gradient, train/eval và checkpoint trước khi đọc Transformer.

[Chặng 3 Machine Learning](03-machine-learning/README.md) có 41 bài, 82 câu luyện và project pipeline/API để ôn split, baseline, metric và lựa chọn model trước khi sang mạng nơ ron.

Nếu cần ôn, [Chặng 2 Toán phục vụ AI](02-math-for-ai/README.md) có 6 phần, 34 bài nhỏ và 68 câu luyện. Mỗi bài ML chỉ ra khái niệm cần dùng; không cần học thuộc hết toán nâng cao trước khi thử model đầu tiên.

Phần Python có thêm [project CRUD với API và giao diện](01-python-and-data/07-crud-web-app/README.md), dùng FastAPI, SQLAlchemy và SQLite; backend được tách các lớp để học luồng xử lý một yêu cầu.

## Bắt đầu buổi học đầu tiên

Mở [00 Chuẩn bị môi trường](01-python-and-data/00-setup/README.md), thực hiện các lệnh rồi sang [01 Python cơ bản](01-python-and-data/01-python-basics/README.md). Đọc một bài, chạy ví dụ, tự làm và kiểm tra trước khi chuyển bài.

## Tài liệu tham khảo

Bản tổng hợp là [Cẩm nang học tập và kiến trúc AI Engineer](docs/AI_Engineer_Cam_Nang_Hoc_Tap_Va_Kien_Truc.docx).

Các file khác trong `docs/` là tài liệu tham khảo đã có từ trước; thứ tự học hiện tại dùng bảng lộ trình ở trên.
