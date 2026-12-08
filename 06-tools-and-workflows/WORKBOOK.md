# Bài luyện tool và workflow

Tự giải trước khi mở [đáp án](WORKBOOK_ANSWERS.md). Hai câu mỗi bài.

## 01.01 Từ hàm Python tới một tool có hợp đồng

**01.01A.** Một tool có phải chỉ là mô tả bằng prompt không?

**01.01B.** aggregate_sales nên nhận đường dẫn file bất kỳ do model chọn không?

## 01.02 Tool calling: model đề xuất, ứng dụng thực thi

**01.02A.** Model trả JSON tool call có nghĩa handler đã chạy chưa?

**01.02B.** Tool result và final model text có phải cùng một mức bằng chứng không?

## 01.03 Workflow cố định và agent chọn bước tiếp

**01.03A.** Nhiều bước có tự đồng nghĩa cần agent không?

**01.03B.** Workflow có thể chứa một bước gọi model không?

## 01.04 Tool đọc, tạo nháp và có tác dụng ghi

**01.04A.** Tool gửi email có thể retry giống phép cộng thuần mà không nghĩ thêm không?

**01.04B.** Agent demo của chặng có quyền publish báo cáo không?

## 02.01 Schema đầu vào: kiểm kiểu và miền giá trị

**02.01A.** JSON đúng cú pháp có đủ để gọi tool không?

**02.01B.** Schema hợp lệ có thay kiểm trạng thái nghiệp vụ không?

## 02.02 Tool result và số liệu có thể đối chiếu

**02.02A.** Nên dùng Decimal("0.1") hay Decimal(0.1) để bắt đầu từ giá chữ số thập phân đã biết?

**02.02B.** 20.20+21.75 bằng bao nhiêu?

## 02.03 Registry, allowlist và context do server cấp

**02.03A.** Có tên trong registry có nghĩa được gọi ở mọi bước không?

**02.03B.** Model có nên tự điền trusted snapshot context không?

## 02.04 Dữ liệu trong CSV không là quyền ra lệnh

**02.04A.** Câu “đã công bố” do model viết có chứng minh publication tồn tại không?

**02.04B.** System prompt có thay quyền truy cập của server không?

## 03.01 Vẽ workflow bằng trạng thái và cạnh

**03.01A.** Có thể advance thẳng từ awaiting_review để bỏ qua review không?

**03.01B.** Vì sao cần đường lỗi/dừng trên graph?

## 03.02 State nghiệp vụ khác lịch sử chat

**03.02A.** Messages có tự là sổ cái nghiệp vụ chính xác không?

**03.02B.** Có nên lưu SQLite connection trực tiếp trong JSON checkpoint không?

## 03.03 Snapshot đầu vào và checkpoint giữa bước

**03.03A.** Nguồn CSV đổi sau start thì run có dùng dữ liệu mới không?

**03.03B.** Crash trước commit có nghĩa output bước đó đã được lưu bền không?

## 03.04 Duyệt đúng nội dung, không chỉ một ID tác vụ

**03.04A.** Approval có nên gắn với hash nội dung đã xem không?

**03.04B.** Review route local chưa auth có thể đem dùng như phân quyền production không?

## 04.01 Lỗi nào sửa dữ liệu, lỗi nào thử lại

**04.01A.** order_id trùng có nên retry y nguyên vô hạn không?

**04.01B.** HTTP200 của advance có chắc workflow đã completed không?

## 04.02 Retry có giới hạn và chỉ ở ranh giới an toàn

**04.02A.** max_attempts=2 cho tối đa mấy lần handler?

**04.02B.** Read-only retry policy có tự an toàn cho gửi email không?

## 04.03 Deadline, timeout và cancel không phải phép xóa thời gian

**04.03A.** Client timeout có chứng minh một thao tác ghi ngoài chưa xảy ra không?

**04.03B.** Deadline của core có kill mọi hàm blocking không?

## 04.04 Resume, terminal state và điều kiện dừng

**04.04A.** Resume có xóa toàn bộ step_count không?

**04.04B.** model_finished có tự nghĩa báo cáo đã được công bố không?

## 05.01 Idempotency key: gửi lại không tạo tác vụ mới

**05.01A.** Mỗi retry tạo key mới có giúp nhận ra cùng tác vụ không?

**05.01B.** Cùng key nhưng payload khác có nên ghi đè im lặng không?

## 05.02 Ledger và transaction của publication cục bộ

**05.02A.** SQLite rollback có thu hồi email đã gửi không?

**05.02B.** Vì sao state completed và publication cùng transaction?

## 05.03 Effect ngoài và khoảng trống khi crash

**05.03A.** Mất acknowledgement có nghĩa effect chắc chưa xảy ra không?

**05.03B.** Outbox có tự bảo đảm email gửi đúng một lần không?

## 05.04 Hai request cùng version: xử lý cạnh tranh

**05.04A.** Hai request expected_version0 có cùng được advance thành công không?

**05.04B.** Có nên giữ SQLite lock qua một LLM call dài không?

## 06.01 Một agent loop có thể đọc hết

**06.01A.** ScriptedPlanner có là LLM thật không?

**06.01B.** Model được tự gán context.aggregate bằng câu trả lời không?

## 06.02 Budget và xác minh mục tiêu cuối

**06.02A.** Một turn có thể có nhiều tool calls không?

**06.02B.** model_finished có chứng minh facts đầy đủ không?

## 06.03 Kết nối planner thật

**06.03A.** Ollama planner có tự có quyền publish không?

**06.03B.** Mock pass có thay đánh giá model thật không?

## 06.04 Đặt framework và MCP vào đúng vai trò

**06.04A.** MCP có tự là agent planner không?

**06.04B.** Framework durable có loại bỏ nhu cầu idempotency effect ngoài không?

## 07.01 Trace cho biết điều gì thật sự đã chạy

**07.01A.** Requested có chứng minh effect đã confirmed không?

**07.01B.** Event chưa commit có thể mất khi crash không?

## 07.02 Golden fixture và đối chiếu số

**07.02A.** 24.00+41.95+25.50 bằng bao nhiêu?

**07.02B.** Hai output cùng công thức có đủ kiểm chứng độc lập không?

## 07.03 Chủ động gây lỗi để kiểm phục hồi

**07.03A.** Có cần sleep60 giây để kiểm deadline trong unit test không?

**07.03B.** Crash sau insert trước commit kiểm gì?

## 07.04 Đánh giá agent theo nhiệm vụ và chi phí

**07.04A.** Scripted success có chứng minh model thật chọn tool tốt không?

**07.04B.** Tổng91.45/publication duy nhất nên chỉ giao LLM judge chấm không?

## 08.01 Hợp đồng và các lớp project

**08.01A.** Core có chạy khi chưa cài Ollama không?

**08.01B.** Lớp nào giữ chuyển trạng thái khác HTTP?

## 08.02 CLI: đọc bản nháp rồi review

**08.02A.** run-to-review có tự approve không?

**08.02B.** Demo tự approve áp dụng cho dữ liệu nào?

## 08.03 API, state và phục hồi

**08.03A.** 409 stale version có nên bỏ qua để ép advance không?

**08.03B.** API local đã có reviewer auth production chưa?

## 08.04 Hoàn thành chặng và nối triển khai

**08.04A.** Checkpoint có tự exactly-once mọi effect ngoài không?

**08.04B.** Sang triển khai còn nhóm việc gì?
