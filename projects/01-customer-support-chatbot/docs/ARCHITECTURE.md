# Kiến trúc và luồng xử lý

## Tách lớp để biết phải sửa ở đâu

`main.py` là composition root: đọc Settings, tạo engine/session factory, ghép repository, tool và provider, đăng ký routes/middleware rồi quản lý đóng tài nguyên. Những file còn lại không tự import instance `app` để tìm dependency.

Route nhận schema Pydantic và owner của phiên, gọi đúng thao tác rồi trả response. `ChatService` điều phối một lượt chat; nó không tự viết SQL hoặc dựng giao thức Ollama. `TurnRepository` quản lý tiến độ/idempotency; `ConversationRepository` quản lý lịch sử, ticket và feedback. Provider chỉ biết history, tools và cách trả `BotReply`.

```mermaid
flowchart TD
    A["Vue: component và useChat"] --> B["FastAPI: route và schema"]
    B --> C["ChatService"]
    C --> D["TurnRepository"]
    D --> E["SQLite"]
    C --> F["ChatProvider"]
    F --> G["Cloudflare, Ollama hoặc Demo"]
    F --> H["StoreTools"]
    H --> I["Chính sách và đơn hàng"]
```

`ChatProvider` là Protocol nhỏ để test/thay adapter. Không thêm abstract factory hoặc generic repository cho mọi bảng khi chúng chưa giải quyết vấn đề cụ thể. Hai repository có những thao tác nghiệp vụ khác nhau, không chỉ bọc lại các lệnh CRUD.

## Một lần gửi tin nhắn đi qua đâu?

1. UI tạo hội thoại bằng `{}` theo provider mặc định của backend khi chưa có hội thoại; không có bộ chọn model hoặc demo. UI sinh `request_id` và gửi content. FastAPI kiểm kiểu strict, độ dài và trường dư; middleware gán request ID của HTTP, giới hạn body và tìm scope phiên.
2. Repository mở transaction SQLite `BEGIN IMMEDIATE`, kiểm owner, key, trạng thái hội thoại và lượt đang chạy. Nó lưu turn/user message rồi commit.
3. Service gọi provider **sau khi transaction đã đóng**. HTTP chậm không giữ writer lock database.
4. Cloudflare hoặc Ollama đề xuất tool; app kiểm allowlist và schema. Tool tra đơn chỉ được dùng mã/email đã xuất hiện nguyên định danh trong lời người dùng. Tool result trả vào vòng chat; tối đa 4 lượt model và 6 tool calls.
5. Repository mở transaction mới, kiểm attempt token còn hiện hành, lưu assistant message + nguồn + trạng thái completed cùng lần commit.
6. UI đọc lại detail và danh sách. Nguồn được render từ output tool; nội dung model được Vue escape dưới dạng text.

```mermaid
flowchart TD
    A["Reserve turn và user message"] --> B["Commit, thả khóa DB"]
    B --> C["Gọi model và tool"]
    C --> D{"Kết quả hợp lệ?"}
    D -->|Có| E["Kiểm attempt token, lưu reply và completed"]
    D -->|Không| F["Lưu failed và mã lỗi"]
    F --> G["Retry cùng request_id"]
    G --> A
```

Không stream token ở bản này: một response hoàn chỉnh giúp thấy rõ lúc nào reply được xác nhận và lưu. Giao diện hiển thị trạng thái chờ; đóng tab không đồng nghĩa backend đã hủy HTTP request tới model.

## Gửi trùng, cạnh tranh và process bị ngắt

`UNIQUE(conversation_id, request_id)` định danh một yêu cầu logic. Cùng key/cùng content đã completed trả lại assistant message cũ, `replayed=true`. Cùng key nhưng content khác báo 409. Request thất bại có thể thử lại cùng key, không tạo thêm user message.

Một partial unique index giới hạn mỗi hội thoại một turn running. Writer lock chỉ giữ trong reserve/finalize; hội thoại khác vẫn có thể ghi khi model đang chờ. Trong một hội thoại, send/delete/handoff đều chặn khi có turn running còn hiệu lực. Đổi tên không thay nội dung hay trạng thái lượt đang chạy.

Lease mặc định 150 giây cho phép phục hồi khi process chết, thay vì kẹt running mãi. Khi lease hết, retry/new request có thể thay thế lượt cũ. Attempt token mới bảo vệ bước finalize: kết quả muộn của attempt cũ bị từ chối. Lease không là cơ chế hard kill tiến trình model và chưa là distributed lock cho hệ nhiều máy.

Nếu crash sau nhận kết quả model nhưng trước commit, retry có thể gọi model lần nữa. Ứng dụng bảo vệ một cặp message đã commit, không hứa một lần gọi model duy nhất. Tool hiện chỉ đọc, nên không phát sinh hoàn tiền/gửi email khi gọi lại.

## Phiên, dữ liệu và ranh giới quyền

Cookie ngẫu nhiên 256-bit là bearer token của phiên ẩn danh, HttpOnly/SameSite=Strict; DB chỉ giữ SHA256 làm owner_id. Mọi truy cập hội thoại/tin nhắn/ticket/feedback đều kiểm owner. ID UUID không được dùng thay kiểm quyền. Test xác minh phiên khác nhận 404 với tất cả thao tác.

Cookie Secure=false phù hợp HTTP loopback hiện tại; khi xây sản phẩm public cần tài khoản, quyền khách hàng/nhân viên, HTTPS, CSRF/rate limit và chính sách lưu dữ liệu phù hợp. Không coi email đặt hàng như một phương thức xác thực cho dữ liệu khách hàng thật.

Tool không nhận URL provider, đường dẫn file, SQL hoặc code từ model. Hai tool cho phép là đọc chính sách và tra đơn; lookup chỉ một lần mỗi lượt để hạn chế dò thông tin. Các nguồn đã dùng được lưu riêng khỏi model text, nhưng chưa có bộ kiểm chứng mọi câu model nói đều được nguồn hỗ trợ.

Ticket được tạo từ thao tác người dùng trên UI; model không có tool tự phê duyệt, hoàn tiền hoặc tự gửi yêu cầu tới người khác. Handoff chuyển conversation sang trạng thái chờ; resume đóng ticket local và bật bot lại.

## Database và thay đổi schema

Alembic `0001` đóng băng schema khởi tạo; không import metadata hiện hành để tạo bảng trong migration cũ. Lệnh init-db áp dụng migration và seed fixture còn thiếu. Server yêu cầu database đã migrate, không chạy create_all trong request.

Bảng conversations lưu owner/provider/status; turns lưu idempotency, lease, attempt và kết quả; messages lưu nội dung/rating; orders giữ fixture; tickets giữ yêu cầu local. Foreign keys có ON DELETE CASCADE; SQLite được bật foreign_keys ở từng connection. Xóa hội thoại là xóa thật trong local DB, nên UI hỏi xác nhận.

Cấu hình này dành cho một máy và SQLite. Nếu chuyển PostgreSQL, cần thay khóa/partial index tương ứng và kiểm lại concurrency, không chỉ đổi URL rồi tuyên bố đã hỗ trợ.

## Các giới hạn được đặt rõ

| Giới hạn | Giá trị mặc định | Ý nghĩa |
| --- | ---: | --- |
| Tin nhắn người dùng | 2000 ký tự | Chặn input quá dài |
| Body HTTP ghi | 16384 bytes | Middleware chặn khi đọc stream body |
| Một hội thoại | 100 lượt | Giữ lượng dữ liệu trả detail có giới hạn |
| Context lịch sử | 10 cặp, 16000 ký tự | Chỉ cặp completed, ưu tiên gần nhất |
| Vòng model | 4 | Chặn agent loop vô hạn |
| Tool calls | 6, lookup tối đa 1 | Giới hạn quyền thực thi và dò đơn |
| Timeout | 45 giây | Kiểm thời gian giữa lượt và timeout HTTP từng lần gọi |

Timeout HTTP theo phase/hoạt động không là hard wall-clock deadline cho mọi trường hợp blocking. Chưa có worker, queue, durable token stream, model benchmark hay tự scale; bản local giúp thấy ranh giới nghiệp vụ trước khi thêm vận hành.
