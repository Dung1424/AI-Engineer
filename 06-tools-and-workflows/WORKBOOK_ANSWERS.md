# Đáp án bài luyện tool và workflow

Đối chiếu sau khi tự tính; đổi số/điều kiện để kiểm tra khả năng giải thích.

## 01.01 Từ hàm Python tới một tool có hợp đồng

**01.01A.** Không; cần implementation và hợp đồng/quyền thực thi.

**01.01B.** Không trong project này; server cấp snapshot từ catalog đã cho phép.

## 01.02 Tool calling: model đề xuất, ứng dụng thực thi

**01.02A.** Chưa; ứng dụng còn phải kiểm tra và thực thi.

**01.02B.** Không; facts tool cần hợp đồng/đối chiếu, model text vẫn có thể diễn đạt sai.

## 01.03 Workflow cố định và agent chọn bước tiếp

**01.03A.** Không; nhiều luồng có thứ tự/nhánh xác định.

**01.03B.** Có; nếu đầu vào/đầu ra và quyền của bước đó được kiểm soát.

## 01.04 Tool đọc, tạo nháp và có tác dụng ghi

**01.04A.** Không; hành động có thể lặp và cần kiểm soát/idempotency phù hợp.

**01.04B.** Không; allowlist chỉ validate/aggregate read-only.

## 02.01 Schema đầu vào: kiểm kiểu và miền giá trị

**02.01A.** Không; kiểu, miền, quyền và điều kiện vẫn cần kiểm.

**02.01B.** Không; engine/executor kiểm phần đó riêng.

## 02.02 Tool result và số liệu có thể đối chiếu

**02.02A.** Decimal("0.1") để tránh lấy sai khác float làm đầu vào.

**02.02B.** 41.95.

## 02.03 Registry, allowlist và context do server cấp

**02.03A.** Không; allowlist và trạng thái còn giới hạn.

**02.03B.** Không; context tin cậy do ứng dụng cấp.

## 02.04 Dữ liệu trong CSV không là quyền ra lệnh

**02.04A.** Không; kiểm ledger/state/kết quả thực thi.

**02.04B.** Không.

## 03.01 Vẽ workflow bằng trạng thái và cạnh

**03.01A.** Không; engine chặn cạnh đó.

**03.01B.** Để biết trạng thái bền và cách kết thúc/phục hồi, không chỉ mô tả happy path.

## 03.02 State nghiệp vụ khác lịch sử chat

**03.02A.** Không; state/ledger có hợp đồng riêng.

**03.02B.** Không; lưu dữ liệu/định danh cần thiết, tạo tài nguyên runtime khi chạy.

## 03.03 Snapshot đầu vào và checkpoint giữa bước

**03.03A.** Không; run dùng snapshot đã lưu.

**03.03B.** Không; bước có thể được chạy lại sau rollback.

## 03.04 Duyệt đúng nội dung, không chỉ một ID tác vụ

**03.04A.** Có; để phát hiện nội dung thay đổi.

**03.04B.** Không; cần danh tính/quyền/audit thực tế.

## 04.01 Lỗi nào sửa dữ liệu, lỗi nào thử lại

**04.01A.** Không; cần sửa dữ liệu/tạo tác vụ phù hợp.

**04.01B.** Không; phải đọc status/error của run.

## 04.02 Retry có giới hạn và chỉ ở ranh giới an toàn

**04.02A.** Hai lần tổng cộng.

**04.02B.** Không; effect ngoài cần chính sách chống lặp riêng.

## 04.03 Deadline, timeout và cancel không phải phép xóa thời gian

**04.03A.** Không; cần kiểm outcome/chống lặp phù hợp.

**04.03B.** Không; nó hợp tác qua check_deadline, không preempt code bất kỳ.

## 04.04 Resume, terminal state và điều kiện dừng

**04.04A.** Không.

**04.04B.** Không; cần kiểm state/facts/publication thực tế.

## 05.01 Idempotency key: gửi lại không tạo tác vụ mới

**05.01A.** Không; key cần ổn định theo tác vụ đang thử lại.

**05.01B.** Không; cần conflict hoặc một giao ước rõ khác.

## 05.02 Ledger và transaction của publication cục bộ

**05.02A.** Không.

**05.02B.** Để không commit một bên mà bỏ dở bên kia trong phạm vi DB này.

## 05.03 Effect ngoài và khoảng trống khi crash

**05.03A.** Không.

**05.03B.** Không; còn cần xử lý delivery lặp và đối soát phù hợp.

## 05.04 Hai request cùng version: xử lý cạnh tranh

**05.04A.** Không; một tiến, bên kia conflict theo hợp đồng core.

**05.04B.** Không; đó không phải phạm vi bước ngắn đang thiết kế.

## 06.01 Một agent loop có thể đọc hết

**06.01A.** Không; đó là fixture kiểm loop.

**06.01B.** Không; facts chỉ từ tool result hợp lệ.

## 06.02 Budget và xác minh mục tiêu cuối

**06.02A.** Có.

**06.02B.** Không; phải kiểm mục tiêu nghiệp vụ riêng.

## 06.03 Kết nối planner thật

**06.03A.** Không.

**06.03B.** Không.

## 06.04 Đặt framework và MCP vào đúng vai trò

**06.04A.** Không.

**06.04B.** Không.

## 07.01 Trace cho biết điều gì thật sự đã chạy

**07.01A.** Không.

**07.01B.** Có; phải hiểu transaction boundary.

## 07.02 Golden fixture và đối chiếu số

**07.02A.** 91.45.

**07.02B.** Không; chúng có thể cùng lặp một lỗi.

## 07.03 Chủ động gây lỗi để kiểm phục hồi

**07.03A.** Không; có thể dùng clock giả theo giao ước.

**07.03B.** Kiểm rollback atomic publication/checkpoint trong DB.

## 07.04 Đánh giá agent theo nhiệm vụ và chi phí

**07.04A.** Không.

**07.04B.** Không; dùng assertions/code cho các điều kiện xác định.

## 08.01 Hợp đồng và các lớp project

**08.01A.** Có.

**08.01B.** WorkflowEngine; API/CLI gọi theo giao ước.

## 08.02 CLI: đọc bản nháp rồi review

**08.02A.** Không.

**08.02B.** Fixture giả lập trong DB demo cục bộ riêng.

## 08.03 API, state và phục hồi

**08.03A.** Không; đọc state mới và quyết định phù hợp.

**08.03B.** Chưa.

## 08.04 Hoàn thành chặng và nối triển khai

**08.04A.** Không.

**08.04B.** Đóng gói, cấu hình, kiểm thử, quyền/tài nguyên, quan sát, phát hành/khôi phục và trình bày kết quả/giới hạn.
