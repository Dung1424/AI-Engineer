# Đọc repo từ một thao tác cụ thể

Mục tiêu đầu tiên là tự lần theo được **file → chunk → vector → retrieval → context → answer → citation**. Chưa cần đọc mọi file theo thứ tự thư mục. Hãy chạy app và nhìn một kết quả thật trước khi mở code.

## Buổi 1 — Hiểu đoạn nguồn được tạo ở đâu

Nạp tài liệu mẫu, mở **Giờ mở cửa** trên giao diện. So sánh với [opening-hours.md](../backend/data/documents/opening-hours.md): phần text trong app có cùng nội dung nhưng đã qua bước chuẩn hóa.

| Thứ tự | File | Câu hỏi cần trả lời được |
| --- | --- | --- |
| 1 | [routes.py](../backend/src/document_rag/api/routes.py) | File multipart đi vào endpoint nào? Route gọi ai? |
| 2 | [library.py — service](../backend/src/document_rag/services/library.py) | Parse, chia đoạn và lưu được gọi theo thứ tự nào? |
| 3 | [parsing.py](../backend/src/document_rag/services/parsing.py) | File nào được nhận? Vì sao PDF scan không đủ? |
| 4 | [chunking.py](../backend/src/document_rag/services/chunking.py) | Vì sao chunk cần page, start, end và overlap? |
| 5 | [library.py — repository](../backend/src/document_rag/repositories/library.py) | Vì sao thêm dữ liệu và tăng revision phải cùng transaction? |

**Tự kiểm:** tải lại chính file đó. Bạn cần giải thích được vì sao số tài liệu và revision không tăng. Viết một đoạn TXT dài hơn 800 ký tự, thêm vào app rồi quan sát chỗ các chunk chồng lấn. Chỉ cần hiểu cách chia/vị trí; chưa học thêm model ở bước này.

## Buổi 2 — Tại sao hỏi được sau khi lập chỉ mục?

Đọc [indexing.py](../backend/src/document_rag/services/indexing.py), sau đó [lexical.py](../backend/src/document_rag/providers/lexical.py). TF-IDF học vocabulary và IDF **từ các chunk của kho**, tạo một vector cho mỗi chunk. Khi hỏi, nó biến câu hỏi thành vector bằng vocabulary/IDF đã lưu, không fit lại bằng câu hỏi.

Đọc tiếp [indexes.py](../backend/src/document_rag/repositories/indexes.py): một hàng matrix phải luôn khớp đúng chunk ID cùng vị trí. Matrix có đủ số chiều nhưng đảo thứ tự ID vẫn dẫn đến gắn nguồn sai. Vì vậy snapshot phải lưu cả recipe và thứ tự chunk, đồng thời kiểm revision.

**Tự kiểm:** thêm một file sau khi build. Vì sao app chặn hỏi thay vì dùng index cũ? Nếu hai lần build chạy cùng lúc, kiểm `previous_id` giúp tránh tình huống nào?

## Buổi 3 — Lần theo một câu hỏi

Hỏi **“Thư viện mở cửa thứ Bảy lúc mấy giờ?”** rồi đọc theo bảng:

| Thứ tự | File | Điều cần nhìn |
| --- | --- | --- |
| 1 | [schemas.py](../backend/src/document_rag/domain/schemas.py) | Request hợp lệ, top-k, ngưỡng, mode, request ID |
| 2 | [answering.py](../backend/src/document_rag/services/answering.py) | Snapshot → reserve → retrieval → generate → validate → complete |
| 3 | [retrieval.py](../backend/src/document_rag/services/retrieval.py) | Cosine, xếp hạng, ngưỡng và budget context |
| 4 | [generation.py](../backend/src/document_rag/providers/generation.py) | Trích đoạn khác Ollama ở đâu? |
| 5 | [questions.py](../backend/src/document_rag/repositories/questions.py) | Chống trùng, retry và kiểm dữ liệu trước khi lưu |

Mở tab **Đoạn tìm thấy**: không phải mọi retrieved hit đều nằm trong context. Ở câu ví dụ, đoạn giờ mở cửa đạt ngưỡng trong khi các đoạn cùng có từ “thư viện” có thể không đạt. Server chỉ chấp nhận citation của chunk đã gửi bộ sinh.

**Tự kiểm:** hỏi **“Mật khẩu Wi-Fi thư viện là gì?”**. Kho có nhắc thư viện nhưng thiếu mật khẩu. Baseline có thể trả đoạn liên quan mà không từ chối. Đây là lỗi answerability; tăng recall hoặc kiểm citation ID không tự sửa được. Đọc [EVALUATION.md](EVALUATION.md) để thấy vì sao cần nhiều phép đo.

## Buổi 4 — Lần từ giao diện và đọc kiểm thử

Trong frontend, bắt đầu [App.vue](../frontend/src/App.vue), sang [api.ts](../frontend/src/services/api.ts), [useLibrary.ts](../frontend/src/composables/useLibrary.ts), [useQuestions.ts](../frontend/src/composables/useQuestions.ts), rồi [AnswerPanel.vue](../frontend/src/components/AnswerPanel.vue) và [DocumentReader.vue](../frontend/src/components/DocumentReader.vue). Theo dõi dữ liệu đi xuống component bằng props và sự kiện đi lên để mở nguồn/lịch sử.

Mở [test_rag.py](../backend/tests/test_rag.py) để thấy các điều phải giữ đúng khi thay retrieval/generator; mở [test_questions.py](../backend/tests/test_questions.py) để hiểu dữ liệu thay đổi giữa lúc gọi model. Frontend có [workspace.test.ts](../frontend/src/composables/workspace.test.ts) kiểm response muộn và retry, [answer.test.ts](../frontend/src/components/answer.test.ts) kiểm hiển thị/citation/escape, cùng [reader.test.ts](../frontend/src/components/reader.test.ts) kiểm vị trí quote có emoji.

Sau bốn buổi, bạn nên vẽ lại được hai luồng trong [ARCHITECTURE.md](ARCHITECTURE.md), chỉ ra transaction bắt đầu/kết thúc ở đâu, và phân biệt **chỉ mục đúng**, **tìm đúng nguồn**, **trả lời đúng nội dung**. Khi đó mới làm [MODEL_SETUP.md](MODEL_SETUP.md), đổi từng công đoạn và đánh giá lại bằng cùng bộ câu hỏi.
