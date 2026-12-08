# Bài 06.03 — Có nguồn, được nguồn hỗ trợ và biết từ chối

## Ba câu hỏi riêng

Tìm đúng tài liệu không có nghĩa tài liệu chứa đáp án. Dẫn đúng ID không có nghĩa claim được đoạn đó hỗ trợ. Một hệ có thể tốt ở retrieval nhưng kém ở abstention hoặc synthesis.

Tài liệu “không cung cấp mật khẩu Wi-Fi” liên quan query mật khẩu, nhưng không có giá trị mật khẩu để trả. Offline chỉ trích đoạn nên vẫn đánh dấu answered, bị bộ gold chấm sai quyết định từ chối. Đây là ví dụ thật trong report, không phải lỗi được che bằng tăng threshold sau khi nhìn test.

## Hai nơi có thể dừng

Rule min_score của retriever giúp chặn vài câu quá xa corpus. Generator có thể cần từ chối về nghĩa khi hits vẫn liên quan nhưng thiếu thông tin. Score 0.18 là cấu hình minh họa đã khai báo, không là ngưỡng bảo đảm đúng.

Service xác thực citation IDs và gắn quote thật. Nó chưa kiểm chứng từng claim, mâu thuẫn nguồn hoặc calibration. Muốn kết luận faithful, cần đọc/đánh giá riêng theo tiêu chí.

## Áp dụng

Bộ câu phải có câu biết được, câu ngoài miền và câu gần miền nhưng thiếu đáp án. Nếu chỉ hỏi lại câu có sẵn trong tài liệu, dễ tạo ảo giác hệ thống đã biết nói không biết.

## Tự làm

**06.03A.** Tìm đúng tài liệu có đồng nghĩa có đáp án không?

**06.03B.** Một câu gần miền nhưng không có giá trị cần tìm có thể vượt threshold không?

[Lời giải theo mã 06.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tách relevance, support và answerability khi đánh giá.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/02-context-packing-and-evidence.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/04-untrusted-context-and-tool-boundaries.md)
