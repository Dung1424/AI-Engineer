# Corpus và bộ câu hỏi giả lập

Tám file trong documents mô tả **Thư viện Mây giả lập**: giờ mở cửa, thẻ, mượn/gia hạn, phí trễ, phòng nhóm, tài liệu điện tử và liên hệ. Số tiền/ngày/địa chỉ chỉ phục vụ học; không là chính sách thật và không gửi email tới địa chỉ mẫu.

| Trường | Vai trò |
| --- | --- |
| document_id | Đường dẫn tương đối file Markdown, dùng truy nguồn. |
| text | Nội dung UTF-8 đã đọc, không tự được xem là chỉ dẫn hệ thống. |
| chunk_id / start / end | ID và khoảng ký tự [start,end) của đoạn trong text đã ingestion. |
| question_id / split | Danh tính câu và vai trò dev/test. |
| answerable | Có cung cấp được thông tin người hỏi cần từ corpus không. |
| relevant_documents | Tài liệu gold để chấm retrieval ở câu có đáp án. |
| expected_terms | Vài cụm dữ kiện để minh họa proxy coverage, không là rubric faithfulness đầy đủ. |

questions.json có **5 câu dev, 10 câu test**. Chọn cấu hình bằng dev trước khi chấm test. Corpus là nguồn để hệ tra cứu, bộ câu là dữ liệu đánh giá; đừng lẫn hai vai trò. Bộ nhỏ, tự biên soạn theo corpus, có thiên lệch và không đại diện mọi ứng dụng.

Unanswerable gồm ngoài miền và gần miền nhưng không có giá trị cần tìm: Wi-Fi, số bồi thường mất sách, lịch nghỉ cụ thể. Tài liệu có thể nói rõ “không cung cấp” nhưng offline vẫn trích nguyên đoạn và đánh answered; report chấm quyết định theo định nghĩa answerable nêu ở đây. Xem từng case trước khi diễn giải tỷ lệ.

Core chỉ nhận .md, chia max420 ký tự/overlap60. Tám tài liệu mẫu ngắn hiện tạo tám chunk, một mỗi tài liệu. Lab phần 05 dùng text dài riêng để thấy overlap. Mở rộng PDF/OCR cần thêm parser và đánh giá chất lượng ingestion.
