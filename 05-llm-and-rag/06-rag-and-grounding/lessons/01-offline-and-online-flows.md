# Bài 06.01 — RAG có hai luồng cần đọc riêng

## Lập chỉ mục và hỏi đáp

Luồng chuẩn bị: tài liệu→ingest→chunk→biểu diễn→index. Luồng mỗi câu hỏi: query→cùng biểu diễn→retrieve→chọn/đóng gói context→generator→kiểm tra→response có nguồn. Không cần ingest toàn bộ corpus lại cho mỗi request.

RAG là cách tăng cường sinh bằng retrieval; project offline thay generator bằng trích nguyên chunk để kiểm tra đường dữ liệu. Nó không gọi LLM và không được dùng để báo chất lượng sinh RAG thật.

## Một câu đi xuyên hệ thống

Hỏi “Phí thẻ mỗi năm bao nhiêu?”: retriever tìm membership.md, service kiểm score/context, generator tạo draft. App xác thực source IDs rồi lấy quote từ index. Chỉ trong mode ollama_llm mới có model chat thực sự được gọi.

Nếu retrieval không có bằng chứng, service trả abstained=true, không gọi generator. Nếu provider hỏng, trả lỗi provider; không coi đó là không biết hoặc âm thầm offline.

## Áp dụng

Vẽ hai luồng và chỉ rõ trạng thái nào được lưu: corpus, index, weights model và lịch sử (nếu có) khác nhau. Debug theo điểm đầu tiên sai trong luồng thay vì thay model ngay khi đáp án cuối có vấn đề.

## Tự làm

**06.01A.** Mỗi query có phải ingest lại toàn bộ tài liệu không?

**06.01B.** Offline_extractive có đang sinh bằng LLM không?

[Lời giải theo mã 06.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Vẽ được hai luồng và phân biệt mode thực thi.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/04-vector-stores-and-access.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/02-context-packing-and-evidence.md)
