# Bài 05.04 — Vector store và quyền truy cập nằm ở đâu

## Store không thay embedding model

Embedding model tạo vector, index/store lưu và tìm vector theo metric/metadata. Generator sinh câu trả lời. Ba vai trò có thể nằm ở ba dịch vụ khác nhau; dùng một thư viện orchestration không làm chúng trở thành một model duy nhất.

Project nhỏ giữ index JSON và tính cosine chính xác trên toàn corpus. Quy mô lớn có thể cần approximate nearest neighbor, persist/update/filter và phân quyền. Khi dùng ANN, có thêm đánh đổi tốc độ/bộ nhớ/recall, không chỉ thay tên database.

## Dữ liệu được phép xem

Nguồn phải được lọc theo người dùng/tổ chức/quyền trước khi đưa vào prompt. Citation không khắc phục việc đã gửi tài liệu bí mật cho người không được phép. Cache cũng phải gắn phạm vi quyền và phiên bản nguồn, tránh tái dùng câu trả lời giữa hai người có quyền khác nhau.

Core chỉ có tài liệu giả lập public, không có ACL/auth nhiều tài khoản. Đó là phạm vi lab, không phải kiến trúc phân quyền production đã hoàn tất.

## Áp dụng

Chọn store theo nhu cầu volume/update/filter/latency và khả năng vận hành, không theo nhãn “AI database”. Đầu tiên giữ một baseline nhỏ có đo lường để biết phần cần thay đang làm gì.

## Tự làm

**05.04A.** Vector database có tự tạo câu trả lời như LLM không?

**05.04B.** Cache câu trả lời có cần xét quyền/phiên bản nguồn không?

[Lời giải theo mã 05.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt embedder/store/generator và đặt quyền trước context.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/03-index-artifacts-and-refresh.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/01-offline-and-online-flows.md)
