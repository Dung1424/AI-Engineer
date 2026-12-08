# Kiến trúc và luồng xử lý

Mây Knowledge là ứng dụng hỏi đáp trên một kho tài liệu có phiên bản. Cốt lõi gồm hai luồng: **chuẩn bị kho** khi thêm tài liệu/lập chỉ mục và **trả lời** khi nhận câu hỏi. Việc lưu tài liệu, tìm kiếm và gọi model có trách nhiệm riêng.

## Các lớp phối hợp thế nào?

| Lớp | Nhận gì, làm gì, trả gì? | File bắt đầu đọc |
| --- | --- | --- |
| API | HTTP → schema hợp lệ và phiên → gọi service → JSON | [routes.py](../backend/src/document_rag/api/routes.py) |
| Service | Điều phối quy tắc và thứ tự công việc; không trực tiếp viết SQL | [answering.py](../backend/src/document_rag/services/answering.py) |
| Repository | Đọc/ghi DB, ràng buộc owner, revision và transaction | [questions.py](../backend/src/document_rag/repositories/questions.py) |
| Provider | Chuyển văn bản thành vector hoặc gọi bộ sinh câu trả lời | [generation.py](../backend/src/document_rag/providers/generation.py) |
| Domain | Schema request/output, snapshot, reservation và lỗi | [schemas.py](../backend/src/document_rag/domain/schemas.py) |
| Composition root | Tạo dependencies, lắp app, đóng tài nguyên khi dừng | [main.py](../backend/src/document_rag/main.py) |

Frontend gọi API qua [api.ts](../frontend/src/services/api.ts). `useLibrary` quản lý kho/chọn tài liệu; `useQuestions` quản lý lượt hỏi, retry và lịch sử. Component hiển thị kết quả, không tự tính cosine hoặc quyết định nguồn nào hợp lệ.

## Luồng 1 — Từ file đến chỉ mục

```mermaid
flowchart TD
    A["Tải TXT, MD hoặc PDF"] --> B["Parse và chuẩn hóa theo trang"]
    B --> C["Chia chunk kèm vị trí"]
    C --> D["Lưu tài liệu, chunk và tăng revision"]
    D --> E["Chọn lập chỉ mục"]
    E --> F["Đọc snapshot kho và revision"]
    F --> G{"Chọn bộ tạo vector"}
    G --> H["TF-IDF"]
    G --> I["E5 local"]
    H --> J{"Kho và active index còn khớp?"}
    I --> J
    J -->|Có| K["Publish snapshot trong transaction"]
    J -->|Không| L["409: cần thử lại"]
```

**Parse:** kiểm loại file, dung lượng, encoding và giới hạn văn bản; chuẩn hóa Unicode NFC và xuống dòng. SHA-256 được tính từ bytes gốc để nhận biết file trùng trong cùng phiên. Không lưu file theo đường dẫn do người dùng gửi.

**Chia đoạn:** mỗi trang được chia riêng, mặc định khoảng 800 ký tự, chồng lấn 120 ký tự; ưu tiên ngắt ở xuống dòng nếu phù hợp. Chunk lưu `page`, `start`, `end` và chính xác đoạn text đó. Vị trí là chỉ số ký tự Python trên văn bản canonical của trang, không phải tọa độ trong PDF.

**Lưu kho:** tài liệu, chunk và lần tăng `corpus_revision` được commit cùng nhau. Upload đúng bytes đã có trả bản hiện có, không tăng revision. Upload nhiều file là các giao dịch riêng; một file lỗi không rollback những file đã nạp thành công.

**Lập chỉ mục:** việc tính vector chạy ngoài transaction ghi. Khi publish, DB kiểm lại cả revision và active index lúc bắt đầu. Nếu người dùng thêm/xóa tài liệu hoặc một lần build khác đã publish, kết quả cũ bị từ chối. Người đọc chỉ thấy snapshot đã publish hoàn chỉnh.

Snapshot chứa danh sách chunk ID theo đúng thứ tự hàng, matrix float32, kích thước và recipe. Recipe TF-IDF có vocabulary/IDF và phiên bản scikit-learn; recipe E5 có tên model, fingerprint và prefix. Vector truy vấn dùng đúng recipe của snapshot. Dữ liệu được lưu bằng JSON và bytes số, không nạp pickle từ file upload.

## Luồng 2 — Từ câu hỏi đến câu trả lời có nguồn

```mermaid
flowchart TD
    A["Câu hỏi và bộ lọc tài liệu"] --> B["Đọc index hợp lệ và giữ chỗ request"]
    B --> C["Vector câu hỏi, cosine và top-k"]
    C --> D["Chọn context theo ngưỡng và budget"]
    D --> E{"Có context?"}
    E -->|Không| F["Chưa đủ thông tin"]
    E -->|Có| G{"Chế độ trả lời"}
    G --> H["Trích nguyên đoạn"]
    G --> I["Ollama sinh JSON"]
    H --> J["Kiểm citation thuộc context"]
    I --> J
    F --> K["Kiểm revision và attempt rồi lưu"]
    J --> K
    K --> L["Hiện câu trả lời và nguồn"]
```

Ví dụ câu hỏi **“Thứ Bảy mở cửa lúc mấy giờ?”**: API kiểm input; repository kiểm phiên và index; retrieval tính độ giống với các chunk thuộc tài liệu đã chọn; đoạn giờ mở cửa được đưa vào context; bộ sinh trả text và ID nguồn; server lấy quote/trang/vị trí từ chunk thật rồi lưu kết quả.

Ba tập dữ liệu cần phân biệt:

| Tập | Ý nghĩa |
| --- | --- |
| `retrieved` | Tối đa `top_k` đoạn có cosine dương, theo thứ tự điểm; có thể còn đoạn dưới ngưỡng |
| `context_ids` | Các đoạn trong retrieved đạt `min_score` và vừa budget; chỉ tập này được gửi bộ sinh |
| `citations` | Các nguồn bộ sinh sử dụng; ID bắt buộc nằm trong context |

Tài liệu được lọc theo owner và bộ lọc **trước khi xếp hạng**. Chọn 1 tài liệu không có nghĩa tìm trên toàn kho rồi bỏ các hit khác. Context giữ nguyên chunk, không cắt dở để lấp budget. Budget hiện là khoảng 5.000 ký tự của các mục context JSON, chưa phải phép đo token đầy đủ cho toàn bộ prompt. Cosine là điểm tương đồng, không phải xác suất câu trả lời đúng.

Ollama chỉ nhận câu hỏi hiện tại cùng context; lịch sử trên giao diện không tự trở thành hội thoại nhiều lượt. System prompt yêu cầu coi tài liệu là dữ liệu tham khảo và bỏ qua chỉ dẫn bên trong, nhưng prompt đơn lẻ không bảo đảm loại bỏ mọi prompt injection. Bộ sinh không có tool thực thi lệnh, truy cập DB hoặc mở URL từ tài liệu.

## Vì sao cần revision và request ID?

**Revision chống trả lời từ kho cũ.** Thêm/xóa tài liệu làm index stale. Câu hỏi mới bị chặn với 409. Nếu tài liệu hoặc active index thay đổi lúc LLM đang chạy, server không commit kết quả từ snapshot cũ. Tính cosine và chờ model không giữ transaction ghi SQLite.

**Request ID chống nhân đôi.** Một key gắn với nội dung, tham số và index. Gửi lại key của lượt hoàn tất trả kết quả đã lưu; dùng lại key cho payload/index khác bị 409. Mỗi phiên chỉ có một lượt đang chạy. Lease cho phép thử lại một lượt bị gián đoạn; attempt token ngăn kết quả muộn của lần cũ ghi đè lần mới. Ràng buộc DB và kiểm token thực hiện phần quyết định, không chỉ khóa nút trên UI.

**Xóa nguồn xử lý cả bản sao trong lịch sử.** Trước khi sinh, lượt hỏi ghi lại các document ID đã retrieved. Xóa tài liệu xóa các lượt hỏi liên quan, kể cả phần quote đã lưu. Nếu xóa giữa lúc gọi model, lần complete không tìm được reservation hợp lệ để ghi lại nội dung cũ. Xóa một tài liệu không liên quan vẫn làm kho đổi revision và chặn kết quả đang chạy.

## Dữ liệu và phạm vi phiên

| Bảng | Vai trò |
| --- | --- |
| `workspaces` | Owner hash, revision kho, active index |
| `documents` | Metadata, hash và văn bản canonical theo trang |
| `chunks` | Đoạn text, trang, vị trí và liên kết tài liệu |
| `index_snapshots` | Recipe, thứ tự chunk và vector matrix của index hiện hành |
| `questions` | Request/attempt/lease, trạng thái, tham số, kết quả và nguồn đã dùng |

Schema được tạo bằng Alembic migration, không `create_all` trong request. Khóa ngoại được bật trên kết nối SQLite; các cập nhật cần tuần tự hóa dùng transaction ghi ngắn. Index cũ bị thay thế khi build mới thành công; lịch sử vẫn giữ thông tin index/revision ở dạng metadata, không phải một cơ chế tái tạo mọi snapshot cũ.

Cookie `rag_session` chứa token ngẫu nhiên, server dùng SHA-256 của token làm owner. Request không được truyền owner tùy ý. Cookie HttpOnly, SameSite Strict; request ghi có kiểm Origin và giới hạn body. Đây là **phân vùng dữ liệu theo phiên ẩn danh trên máy local**, chưa có tài khoản, ACL theo vai trò hay tenant thực tế. Cookie hiện dùng HTTP local, chưa bật Secure. Giữ cùng hostname khi thử.

## Ranh giới kỹ thuật hiện tại

PDF được đọc bằng subprocess có timeout 8 giây, giới hạn 20 trang, số ký tự và dung lượng content stream sau giải nén. Giới hạn này giảm phạm vi xử lý nhưng chưa phải sandbox có trần RAM cứng; PDF nhiều cột/bảng có thể trích sai thứ tự. Không có OCR hoặc parser cấu trúc bảng.

TF-IDF đang dùng matrix dense trong SQLite và quét cosine, có giới hạn 1.000 chunk để giữ bài học gọn. Chưa có ANN/vector database, reranker, hybrid retrieval, tác vụ nền, upload tiến độ hay tải lớn. Model E5 và Ollama có adapter, nhưng model thật chưa được chuẩn bị/đánh giá ở lần kiểm này.

**Citation hợp lệ chỉ chứng minh ID thuộc context và quote đến từ chunk thật.** Nó chưa chứng minh mọi nhận định trong câu trả lời được nguồn hỗ trợ. Muốn phục vụ người dùng thực tế cần đánh giá faithfulness/answerability trên tài liệu đại diện, kiểm tokenizer/context, đăng nhập và quyền nguồn, chính sách lưu/xóa dữ liệu cùng giới hạn vận hành phù hợp. Các phần đó cần thiết kế theo sản phẩm, không có một sơ đồ cố định áp dụng cho mọi dự án AI.
