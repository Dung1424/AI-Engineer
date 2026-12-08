# Kiến trúc và luồng của repo 03

Ứng dụng có hai luồng riêng: **tiếp nhận và trích xuất**, sau đó **đối chiếu và xác nhận**. Người dùng chủ động chọn hóa đơn hay hợp đồng; chưa có model tự phân loại tài liệu. Toàn bộ luồng chạy local, không có dịch vụ LLM bên ngoài.

## Các lớp nối với nhau thế nào?

```mermaid
flowchart TD
    UI["Vue components"] --> STATE["useDocuments: trạng thái và bản nháp"]
    STATE --> HTTP["API client và FastAPI routes"]
    HTTP --> SERVICE["DocumentService"]
    SERVICE --> PARSER["ParsingService: process PDF/OCR"]
    SERVICE --> DOMAIN["Trích trường và kiểm tra schema"]
    SERVICE --> REPO["DocumentRepository"]
    REPO --> DB["SQLite và Alembic"]
```

`main.py` tạo engine, repository, parser và service rồi lắp vào FastAPI. Route không viết SQL, component không tự cộng tiền hoặc quyết định bản server đã được xác nhận. `domain/validation.py` chỉ nhận giá trị, không biết HTTP hoặc SQLite; repository dùng lại để trình bày trạng thái nhất quán.

## Luồng 1: thêm tài liệu

1. Vue gửi `multipart/form-data` gồm file và `kind`.
2. Middleware kiểm Origin và giới hạn body; route đọc tối đa 4 MiB + 1 byte. Không tin MIME do trình duyệt khai báo.
3. Service tính SHA-256, kiểm trùng trong đúng owner và loại tài liệu. Nếu có, trả bản hiện tại, không OCR/trích lại.
4. Parser kiểm extension/signature rồi chạy subprocess với đường dẫn tạm do server tạo. Không dùng tên file người dùng làm đường dẫn lưu, không nhận URL tải file.
5. Worker đọc từng trang: PDF có chữ dùng pypdf; trang không có chữ hoặc ảnh cần PaddleOCR. Nếu có một trang không xử lý được, từ chối cả tài liệu; không âm thầm bỏ trang.
6. Chuẩn hóa Unicode NFC, newline, tạo offsets trên văn bản canonical. OCR giữ điểm và bounding box theo dòng.
7. Baseline tìm nhãn đầu dòng trong template và phần sau dấu `:`. Một giá trị duy nhất trở thành gợi ý. Nhiều giá trị khác nhau giữ tất cả nguồn nhưng để giá trị trống. Thiếu nhãn không được tự đoán.
8. Domain chuẩn hóa ngày/tiền và kiểm tra chéo. Repository mở transaction ghi ngắn, kiểm lại trùng/giới hạn, lưu tài liệu + nguồn + trường + event đầu tiên rồi commit.

Tính toán parser/OCR nằm ngoài transaction SQLite. Cùng upload hai lần chỉ lưu một bản nhờ kiểm lại trong `BEGIN IMMEDIATE` và ràng buộc unique `(owner_id, fingerprint, kind)`. Kho local không có hàng đợi nền: request chờ parser xong, trả 201 hoặc lỗi; giao diện hiển thị đang xử lý trong thời gian đó.

## Luồng 2: từ gợi ý sang bản đã đối chiếu

```mermaid
stateDiagram-v2
    [*] --> needs_review: Trích xuất thành công
    needs_review --> needs_review: Lưu bản đối chiếu và tăng revision
    needs_review --> approved: Không lỗi và đã rà soát tất cả trường
    approved --> needs_review: Lưu sửa đổi mới
    approved --> approved: Tải JSON
```

Các trạng thái có nghĩa:

| Trạng thái | Ý nghĩa |
| --- | --- |
| `needs_review` | Chưa được người dùng xác nhận; có thể còn lỗi hoặc chưa rà soát |
| `approved` | Bản revision hiện tại đã qua quy tắc kiểm tra và người dùng đã xác nhận từng trường |

`approved` không có nghĩa dữ liệu chắc chắn đúng: nguồn gốc có thể sai, người rà soát có thể nhầm và quy tắc hiện tại có phạm vi nhỏ. App không xác minh chữ ký, con dấu, nhà cung cấp hoặc hiệu lực văn bản.

Frontend có **bản nháp** riêng với bản server. Chỉnh một giá trị trên UI bỏ dấu “Đã đối chiếu” của trường đó. Nút Lưu gửi đủ schema và revision hiện tại; server không tin `canApprove` từ UI mà kiểm lại riêng khi nhận yêu cầu xác nhận. Trường tùy chọn trống được phép xác nhận sau khi người dùng đã rà soát nó. Cảnh báo OCR thấp hoặc nhiều nguồn vẫn cần người dùng tự kiểm, không bị chuyển thành lỗi bắt buộc.

## Chống ghi đè giữa hai cửa sổ

Giả sử A và B cùng mở revision 1. A lưu thành revision 2. B gửi yêu cầu lưu với revision 1 sẽ nhận **409 `revision_conflict`**. So sánh revision, thay đổi dữ liệu và ghi audit diễn ra trong một transaction; không có khoảng trống để hai writer cùng vượt qua phép kiểm.

UI giữ nguyên bản nháp khi lỗi. Nút “Tải bản mới” yêu cầu người dùng xác nhận bỏ bản nháp trước khi tải lại. App chưa tự ghép nội dung của hai người sửa. Sau khi xác nhận revision 2, dữ liệu thành revision 3; chỉ bản `approved` mới xuất được JSON. Sửa tiếp luôn đưa tài liệu về chờ duyệt.

## Nguồn, gợi ý và giá trị duyệt là ba thứ khác nhau

| Dữ liệu | Có thay đổi khi sửa trường không? |
| --- | --- |
| `pages[].text`, `evidence.quote/start/end` | Không; luôn thuộc nguồn đọc ban đầu |
| `suggested_value` | Không; giữ gợi ý ban đầu của baseline |
| `value`, `reviewed`, `normalized` | Có; thay đổi bằng thao tác đối chiếu và kiểm tra |

Offset là chỉ số ký tự Python trong văn bản NFC, không phải byte hoặc tọa độ PDF. Frontend dùng `Array.from(text)` để cắt theo code point, tránh lệch khi có emoji. Chỉ tô sáng nếu phần cắt đúng bằng quote. Bounding box OCR là tọa độ pixel của ảnh đầu vào/ảnh render PDF; bản này chưa vẽ overlay trên PDF gốc.

Số tiền VND dùng chuỗi số nguyên sau chuẩn hóa, kiểm phép cộng bằng `Decimal`. Không dùng float cho tiền. Ngày dùng kiểu ngày thực, nên `31/02/2026` bị từ chối. Chỉ hỗ trợ VND, không âm hoặc phần thập phân; không tự suy luận tỷ giá, thuế suất hay cấu trúc bảng hàng hóa.

## Database, bảo vệ phiên và giới hạn

`documents` giữ raw file, pages, fields, status và revision. `review_events` giữ action, revision và thay đổi before/after. Xóa tài liệu cascade lịch sử. Đây là lịch sử trong DB có thể chỉnh bởi người có quyền vào máy, không phải audit log chống can thiệp.

Cookie `intake_session` là token ngẫu nhiên; server lưu owner dạng hash, mọi truy vấn theo owner. Không nhận owner từ JSON. Cookie HttpOnly, SameSite Strict, chỉ HTTP local nên chưa Secure. Origin được kiểm cho request ghi, host bị giới hạn local, kết quả không cache và không log nội dung file/cookie.

Không có tài khoản, RBAC, tenant tổ chức, mã hóa DB hay đồng bộ. Parser riêng có timeout, giới hạn file/trang/text/image; kiểm stream sau giải nén có thể phát hiện quá lớn nhưng không ngăn mọi đỉnh RAM trong lúc giải nén. Chưa là sandbox bảo vệ trước PDF cố tình độc hại. Khi dùng ngoài local cần cô lập worker, quota/RAM/CPU, hàng đợi, xác thực và chính sách dữ liệu phù hợp.
