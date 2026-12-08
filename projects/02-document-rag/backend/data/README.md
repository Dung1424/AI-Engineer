# Dữ liệu thực hành của repo 02

`documents/` gồm tám Markdown tự soạn về **Thư viện Mây giả lập**: đăng ký thẻ, mượn, gia hạn, trả trễ, giờ mở cửa, phòng nhóm, tài liệu điện tử và liên hệ. Không dùng chúng làm quy định dịch vụ thật. Không có dữ liệu cá nhân thật hoặc tài liệu khách hàng.

`evaluation-cases.json` có 5 câu dev và 10 câu test; mỗi câu khai báo `answerable`, `relevant_documents`, `expected_terms`. Tên file dùng làm nhãn nguồn vì ID tài liệu sinh mới trong mỗi database. Đây là fixture học cách đo retrieval/answerability, không phải tập huấn luyện model.

Thêm nguồn vào UI làm thay đổi corpus revision. Sửa các fixture trong thư mục không tự cập nhật tài liệu đã nạp trong DB: nội dung mới có bytes/hash mới, cần nạp và lập chỉ mục lại. Để đánh giá tái lập, runner luôn tạo DB tạm từ bộ file hiện tại.

Kết quả, cách hiểu phép đo và lỗi baseline: [EVALUATION.md](../../docs/EVALUATION.md).
