# Cách học repo này từ cơ bản

## Bắt đầu với một ví dụ nhìn thấy được

Chạy app và mở hóa đơn mẫu. Bên trái là chữ đã đọc từ file. Bên phải là các trường như `invoice_number`, `issue_date`, `total`. Dữ liệu chữ chưa tự biết “2.750.000” là tổng tiền; template chỉ ra nhãn nào cần tìm. Khi bấm nguồn, bạn thấy chính xác giá trị xuất phát ở đâu.

Trước khi đọc code, tự trả lời: **đọc chữ, lấy trường và kiểm tra tổng tiền có phải cùng một việc không?** Trong repo, ba việc đó do ba phần khác nhau xử lý.

## Đi theo thứ tự này

| Bước | File nên đọc | Cần hiểu đến mức nào? |
| --- | --- | --- |
| 1 | `backend/data/samples/invoice-clean.txt` | Nhìn nhãn và chỉ ra giá trị bằng tay |
| 2 | `domain/templates.py`, `domain/schemas.py` | Một loại tài liệu có những trường nào, trường nào bắt buộc, evidence chứa gì |
| 3 | `services/extraction.py` | Theo một regex tìm nhãn; tự tính start/end và thử cắt đúng quote |
| 4 | `domain/validation.py` | Phân biệt chuỗi hiển thị và giá trị chuẩn hóa; tự kiểm phép cộng và ngày |
| 5 | `services/parsing.py`, `providers/parser_worker.py` | Vì sao TXT, PDF chữ và ảnh đi các nhánh khác nhau; lỗi OCR khác thiếu trường thế nào |
| 6 | `services/documents.py` | Theo thứ tự upload, review, approve và export; giải thích điều kiện chuyển trạng thái |
| 7 | `repositories/documents.py`, `models.py`, migrations | Một transaction lưu những gì; revision được kiểm ở đâu |
| 8 | `api/routes.py`, `main.py` | HTTP chỉ chuyển dữ liệu vào service và lắp dependencies thế nào |
| 9 | `frontend/src/services/api.ts`, `useDocuments.ts` | Bản nháp khác bản server, gửi/lỗi/cập nhật state thế nào |
| 10 | `FieldEditor.vue`, `SourcePanel.vue`, `ReviewPanel.vue` | Input phát event, nguồn tô sáng và nút xác nhận lấy điều kiện từ đâu |

Các đường dẫn backend trong bảng tính từ `backend/src/document_intake/`, trừ data và migrations. Đọc [ARCHITECTURE.md](ARCHITECTURE.md) để xem các nhánh trên một sơ đồ trước khi đi sâu SQLAlchemy.

## Theo một request cụ thể

Bạn bấm mẫu hóa đơn → `api.sample('invoice')` → POST `/samples/invoice` → service đọc file fixture → parser worker trả một page → extract_fields tìm 9 trường → domain kiểm tra → repository lưu → JSON response → composable tạo bản nháp → component hiển thị.

Khi chọn Lưu, không đọc/OCR lại file. API nhận đủ các field cùng revision, domain chuẩn hóa lại dữ liệu sửa, repository ghi một revision mới và lịch sử. Bởi vậy sửa một giá trị không làm thay đổi văn bản nguồn đã đọc.

## Bài thực hành tăng dần

1. **Giá trị thiếu:** tạo TXT bỏ dòng “Ngày lập”. Quan sát nguồn vẫn đọc được nhưng trường trống và không xác nhận được.
2. **Giá trị trùng:** đặt hai dòng “Số hóa đơn” khác nhau. Giải thích vì sao không tự chọn dòng đầu.
3. **Định dạng:** thử `31/02/2026`, `1.234,56` và `USD`. Đọc lỗi và chỉ ra phạm vi quy tắc đang hỗ trợ.
4. **Sửa có dấu vết:** sửa tổng của mẫu sai lệch, lưu và mở Lịch sử. Kiểm tra quote gốc không đổi.
5. **Hai cửa sổ:** mở cùng tài liệu bằng hai cửa sổ cùng hostname/cookie, sửa lần lượt. Cửa sổ cũ phải gặp 409, không ghi đè bản mới.
6. **Thêm nhãn:** thêm alias “Ngày phát hành” cho `issue_date`, viết test input này rồi thử qua UI.
7. **Thêm quy tắc:** kiểm mã số thuế theo định dạng, tách riêng với kiểm “mã có thật”. Không biến regex thành xác minh doanh nghiệp.
8. **Thử OCR:** làm theo [OCR_SETUP.md](OCR_SETUP.md), dùng ảnh rõ rồi ảnh mờ; so sánh text, điểm OCR và trường đã trích. Ghi lại lỗi thay vì coi điểm model là bảo đảm đúng.

Bạn nắm được bản chất khi có thể chỉ rõ **trường nào đến từ đâu, ai kiểm quy tắc, dữ liệu được commit khi nào và trường hợp nào app phải từ chối xác nhận**. Chưa cần học cách train OCR hoặc bố trí hạ tầng để hiểu và sửa repo này.
