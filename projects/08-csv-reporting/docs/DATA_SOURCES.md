# Dữ liệu mẫu và cách lưu

## Hai CSV hư cấu tự viết

`backend/data/samples/sales.csv` có 24 đơn hư cấu trong tháng 11/2026, kênh Website/Cửa hàng/Đối tác, nhóm Sách/Văn phòng phẩm/Khóa học và trạng thái khác nhau. `amount` là giá trị trên một dòng theo ví dụ, không tự nhân quantity và chưa gán đơn vị tiền. Có dòng refunded âm, pending và cancelled để người học thấy cần xác định phạm vi trước khi gọi tổng là doanh thu.

`data-quality.csv` có 8 dòng hư cấu: số 0.1/0.2, ô thiếu amount, chuỗi `1,200`, NaN, số âm, ô nhóm trống và một nhãn kênh bắt đầu `=SUM(...)`. Nhãn công thức là dữ liệu kiểm export, app không thực thi nó. Các trường hợp này được cố ý tạo, không phải dữ liệu khách hàng hoặc số kinh doanh thật.

Samples được embed vào Go binary khi build. Sửa CSV mẫu cần build lại binary; reload Vue không thay nội dung đã embed. Test/evaluation đọc bản source tương ứng, nên chạy lại sau khi thay samples.

## Parser và source identity

Chọn delimiter rõ ràng, nhận UTF-8/BOM, dùng `encoding/csv` cho quoting/newline. Header trim và không trùng theo chữ thường. Cell gốc sau parsing được lưu; whitespace được trim khi so sánh/tính số, không điền hoặc sửa cell lưu. Reader chuẩn hóa CRLF; raw file byte gốc không được lưu riêng.

Hash SHA-256 gồm delimiter và byte upload, giúp phân biệt cùng file được đọc theo quy tắc khác nhau. Hash không chứng minh dữ liệu đúng nghiệp vụ và không phải chữ ký số. Một file đổi whitespace/line ending có thể thành dataset khác dù nhìn trên bảng giống nhau.

Analysis lưu record ID của các dòng dùng/bị loại; row giữ physical line để tìm trong file. `distinct` là số giá trị không rỗng sau trim, không phải đếm khách hàng/đơn hàng duy nhất có ý nghĩa nghiệp vụ.

## Dữ liệu người dùng

CSV parse, profile, query, result và note lưu SQLite trong runtime. Cookie ẩn danh tách các phiên; xóa cookie không xóa DB, cũng không còn mở lại được dữ liệu phiên cũ bằng UI. Chưa có tài khoản, mã hóa DB, backup/retention hoặc lịch xóa tự động. Xóa dataset cascade các hàng liên quan, chưa bảo đảm xóa vật lý trên SQLite/ổ đĩa/backup.

Mặc định không gửi CSV tới dịch vụ bên ngoài. Nếu bật Ollama, adapter chỉ gọi loopback, gửi facts đã dựng (có thể chứa nhãn nhóm của bạn) để chọn ID. Nội dung log không chứa CSV/cookie. Export JSON vẫn là dữ liệu của phiên, cần tự quản lý file đã tải. CSV export thêm nháy đơn cho nhãn có dấu hiệu formula, làm thay đổi cách biểu diễn nhãn trong bản export; JSON giữ nhãn nguồn.

Dependency dùng Go modules/npm registry và giấy phép upstream tương ứng. Không đưa runtime/cache/module download/binary/database/node_modules vào Git. `go.sum`, package-lock, source và hai CSV nhỏ được giữ để tái tạo.
