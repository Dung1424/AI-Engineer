# Bài 08.01 — Project hỏi đáp: các module làm gì

## Tách theo trách nhiệm

config giữ đường dẫn/chính sách. ingestion đọc nguồn, chunking tạo đơn vị/ID/offset. indexing tạo artifact, retrieval nạp/tìm. prompting chọn context/messages, providers xử lý HTTP model, generation định nghĩa offline/model thật. service điều phối và kiểm citation; schemas giữ giao ước.

api mỏng lo request/lifespan/mã lỗi, cli hỗ trợ chạy trực tiếp, evaluation chấm từng tầng. Không cần một framework agent để có những ranh giới này; bạn cần đọc được dữ liệu đi qua chúng.

## Hai trạng thái riêng

Index từ corpus được lưu; weights của model Ollama nằm ở runtime khác. Lập index không train chat model. Query dùng index đang nạp, không fit TF-IDF lại. Sửa nguồn cần reindex và nạp lại service theo hướng dẫn.

Offline trả nguyên một chunk và mode=offline_extractive. Ollama mode có schema/kiểm citation, nhưng chỉ hoạt động khi model được cấu hình/sẵn sàng. Chưa có server local thì báo lỗi, không tự giả lập.

## Áp dụng

Mở project/README rồi chọn một câu như phí thẻ, truy nó qua /search và /ask. Giải thích module nào quyết định top-k, ngưỡng, text context và source IDs; đó là mốc hiểu kiến trúc.

## Tự làm

**08.01A.** Indexing có train chat model không?

**08.01B.** Schema HTTP có nên chứa trực tiếp logic fit vectorizer không?

[Lời giải theo mã 08.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Truy được hai luồng qua các module và giữ rõ trạng thái.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/04-error-analysis-and-experiments.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/02-run-index-ask-and-api.md)
