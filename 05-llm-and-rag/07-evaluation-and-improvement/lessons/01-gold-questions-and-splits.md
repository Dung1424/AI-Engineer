# Bài 07.01 — Bộ câu hỏi chuẩn và dev/test cho RAG

## Cần biết đang chấm điều gì

Một case gồm question, answerable, relevant_documents và expected_terms minh họa. Relevant documents chấm retrieval; terms chỉ là proxy cho một vài dữ kiện, không thay câu trả lời chuẩn/tiêu chí con người đầy đủ.

Project có 5 câu dev và 10 câu test từ tám tài liệu giả lập. Có câu ngoài miền và câu gần miền thiếu đáp án. Bộ nhỏ và do người biên soạn biết corpus nên có thiên lệch, không là benchmark độc lập đại diện mọi người dùng.

## Dùng đúng vai trò

Chọn chunk/model/k/threshold/prompt bằng dev hoặc protocol phát triển phù hợp. Chốt rồi chấm test. Nếu nhìn lỗi test để đổi hệ, ghi rằng test đã tham gia phát triển; cần một bộ kiểm chứng mới cho kết luận độc lập tiếp theo.

Index corpus dùng để tra cứu không tương đương “train questions”. Cần tránh đưa đáp án/gold test vào tài liệu rồi báo khả năng tổng quát hóa ngoài điều kiện truy xuất đã định.

## Áp dụng

Thêm paraphrase, câu mơ hồ, nhiều điều kiện và câu không biết vào bộ đánh giá. Gắn evidence/span và rubric khi cần đánh giá claim; đừng chỉ sinh 100 câu dễ từ cùng một template rồi coi số lượng là chất lượng.

## Tự làm

**07.01A.** Threshold nên chọn bằng dev hay bằng test rồi lấy số đẹp nhất?

**07.01B.** Bộ 15 câu giả lập có đại diện mọi ứng dụng RAG không?

[Lời giải theo mã 07.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Định nghĩa gold theo từng tầng và giữ vai trò dev/test.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/04-untrusted-context-and-tool-boundaries.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md)
