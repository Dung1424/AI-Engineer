# Bài 08.03 — Kết nối model và embeddings thật

## Mặc định không tải model

Core chạy TF-IDF và trích đoạn offline, không cần key. Muốn model thật, cài/chạy Ollama riêng, xem các model đã có rồi cấu hình OLLAMA_CHAT_MODEL. Không có một tag model bắt buộc cho mọi máy; chọn theo RAM, ngôn ngữ, license và kết quả thử.

Giữ index TF-IDF và chọn generator=ollama là một cấu hình hợp lệ: lexical retrieval kết hợp LLM thật. Muốn semantic retrieval, cấu hình OLLAMA_EMBED_MODEL và lập index backend ollama riêng, giữ cùng model cho query.

## Điều kiện phải đo

Hai endpoint /api/chat và /api/embed có hợp đồng khác. Test MockTransport chỉ chứng minh adapter tạo/đọc đúng dữ liệu. Trong môi trường hiện tại chưa có Ollama server, nên chưa đo chất lượng generation/semantic retrieval thực; báo cáo ghi đúng phạm vi.

Không dùng tiny character LM làm chatbot thay thế: lab đó có 12,168 tham số trên dữ liệu lặp, minh họa next-token training chứ không là LLM pretrained dùng được.

## Áp dụng

Sau khi model thật sẵn sàng, chạy dev trước, đọc answer/evidence và mới chốt để test. Ghi model version/digest, prompt, index và ngưỡng; đừng giữ ngưỡng lexical như bảo đảm cho embedding model mới.

## Tự làm

**08.03A.** TF-IDF retrieval + LLM generator thật có hợp lệ không?

**08.03B.** Test adapter giả có thay phép đo model thật không?

[Lời giải theo mã 08.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Kết nối đúng hai vai trò và phân biệt hợp đồng với chất lượng thực tế.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/02-run-index-ask-and-api.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/04-completion-and-next-stage.md)
