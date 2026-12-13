# M4 — Intent sản phẩm và câu trả lời có nguồn

Cập nhật 12/12/2026. **M4 hoàn tất trong phạm vi local: code, migration, kiểm tự động và 24/24 ca phát triển với GLM thật qua giao diện đã đạt. M3 cũng đã qua hành trình trình duyệt. Tập nghiệm thu giữ riêng thuộc M6; khu staff nhận/trả lời ticket thuộc M5, chưa triển khai.**

## Hành vi mới

- Cloudflare và Ollama trong composition root dùng BoundedChatProvider. Cấu hình mặc định và backend/.env đã chuyển sang GLM-4.7-Flash; giữ nguyên token và các cấu hình riêng khác.
- Câu tự do chỉ có một lần gọi model để nhận intent/topic/evidence. Evidence phải là đoạn nguyên văn của câu hiện tại; topic phải thuộc danh mục đang công bố, intent không lặp. JSON sai/văn bản trần/đề xuất tool hoặc dữ liệu nghiệp vụ không được sửa bằng một lần gọi khác và không trở thành câu trả lời hợp lệ.
- Backend lấy mã từ lời khách trong cùng hội thoại, không lấy mã từ lời assistant. Mã hiện tại thiếu định dạng hoặc có nhiều mã cần hỏi lại; không tự chọn một mã. Lời khách trước chỉ giúp hiểu ngữ cảnh, không tự thêm yêu cầu của lượt cũ.
- Backend tạo ReplyPlan với từng block/trạng thái/tham chiếu nguồn. ReplyValidator kiểm ý định, source, section và field; AnswerRenderer chỉ dựng từ nguồn DB hoặc mẫu cố định. Model không viết số tiền, trạng thái đơn hoặc số ngày vào câu trả lời.
- Chính sách theo topic động; giữ đầy đủ section để không bỏ điều kiện áp dụng. Bản nháp không có trong catalogue. Nội dung quá 8.000 ký tự hoặc catalogue quá cấu hình báo lỗi, không cắt ngầm để làm kết quả đạt.
- Đơn theo ActorContext thật, có revision và fetched_at, hiển thị thời điểm tra theo giờ Việt Nam. Đổi trạng thái sau lúc đọc vẫn giữ snapshot; đổi chủ/thu hồi phiên trước commit chặn kết quả cũ. Chính sách đổi bản công bố trước commit trả source_changed, không lưu assistant message cũ.
- Có action tra đúng một mã đơn qua endpoint riêng, không nhận câu tự do kèm theo và không gọi model. Giao diện từ chi tiết đơn sang chat có nút tra trạng thái; retry giữ endpoint/action/request_id.
- Giới hạn mặc định một lượt AI/khách, hai lượt toàn process, từ chối bận ngay với 503/Retry-After=1. Không giữ transaction DB khi đợi model.

Native ChatOrchestrator/ToolExecutor và prototype IntentClassifier/IntentWorkflow cũ giữ làm tham chiếu. Schema/prompt/fixture và bằng chứng M0 không được thay bằng bộ sản phẩm mới. Các test giao thức native cũ chọn model/profile cũ tường minh; chúng không chứng minh luồng model thật M4 đã đạt.

## Lưu dữ liệu và migration

0004 thêm reply_plan_json/trace_json/action_json vào turns và bot_epoch vào conversations. Reserve/finalize vẫn bảo vệ request key, lease, attempt; epoch ngăn reply cũ sau đổi chế độ. Trace chỉ có model/prompt/workflow, số lần gọi/đọc, usage và thời gian/mã lỗi, không có prompt, cookie, mật khẩu hoặc lời chat. Lỗi ở bước finalize vẫn giữ metadata của lượt model đã chạy.

Đã backup qua SQLite backup API và kiểm phục hồi, migrate bản sao, đối chiếu hash nội dung các cột cũ rồi áp dụng lên file local có backup riêng. Integrity/FK đạt và dữ liệu cũ giữ nguyên:

| Bảng | Trước | Sau |
| --- | ---: | ---: |
| conversations | 7 | 7 |
| turns | 14 | 14 |
| messages | 28 | 28 |
| orders | 3 | 3 |
| users | 6 | 6 |
| products | 4 | 4 |

Biên bản m4-migration.json và backup ở backend/runtime, không đưa vào Git/app học. Runner script dùng DB riêng. Các lượt kiểm UI sau đó có tạo hội thoại kiểm thử trong DB local, cùng đơn MAY-1004 và chính sách bảo hành giả lập được ghi trong M3_REPORT.md; không phát sinh thanh toán thật.

## Kiểm chứng và giới hạn bằng chứng

- Backend: 231 test đạt. Ca câu model tự trả đổi trả 30 ngày trước đây xfail đã chuyển sang regression đạt trên provider sản phẩm, không còn xfail đó.
- Frontend: 41 test đạt; TypeScript/Vite build đạt. Có kiểm retry action giữ endpoint/key; nguồn có revision và thời điểm tra.
- Ruff và pip check đạt. App học: 111 test đạt; kế hoạch, code map và luồng hiện tại đã đồng bộ.
- Kiểm tất định gồm nhiều ý, thiếu mã, mã sai, đơn ngoài quyền, hỏi nối tiếp, assistant bịa mã, topic mới công bố, JSON/evidence sai, thiếu section, deadline, giới hạn đồng thời, policy đổi trước commit, đơn đổi trạng thái/đổi chủ, epoch và replay.

Đã chuẩn bị scripts/check_m4.py và evaluation/support_smoke.py cho 24 ca phát triển qua API ứng dụng, model thật và DB riêng. Đơn của khách A/B được tạo bằng checkout; chính sách động được tạo/công bố qua service, không dùng adapter nguồn fixture M0. Mã runner có test riêng cho đếm lượt và dừng khi transport bị chặn; model mô phỏng ở test runner không được coi là bằng chứng chất lượng model.

Lần thử thật --limit 1 và lần --limit 24 đều dừng ở ca chào đầu với HTTP ứng dụng 503 provider_error; trace transport là ConnectError, chưa có HTTP status/usage từ Cloudflare. Báo cáo lần cuối: dự kiến 24 ca, thực thi 1, đạt 0, một lần thử gọi model; 23 ca chưa chạy. Không dùng độ trễ lượt lỗi để tuyên bố model nhanh hoặc đạt. Raw report ở backend/runtime/m4-smoke/m4-smoke-latest.json.

Trước khi người dùng mở app, chưa thể thử trọn UI: Chrome không kết nối, in-app browser báo connection refused; khi thử khởi động dev.py, cả listener 8010 và 5174 đều bị EPERM. Tại thời điểm đó giữ M3/M4 in_progress. Các kết quả trình duyệt bổ sung bên dưới thay thế trạng thái chờ này.

## Chạy tiếp trên máy

Terminal 1, từ thư mục repo:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot
python3 scripts/dev.py
```

Terminal 2 để kiểm model thật (có thể tiêu quota):

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot
backend/.venv/bin/python scripts/check_m4.py
```

Mở /shop để thử M3, /chat để hỏi chính sách, đơn và câu ghép nhiều ý. Kiểm nguồn chính sách có phiên bản, nguồn đơn có thời điểm. Bộ UI phát triển đã chạy đủ 24/24 và hành trình M3 đạt; có thể chuyển sang M5. Script vẫn hữu ích khi chạy lại trong Terminal có mạng. Bộ phát triển này không thay tập nghiệm thu giữ riêng của M6.

Giới hạn còn lại: model vẫn có thể nhận sai/thiếu ý; renderer dùng đủ section nên câu có thể dài. Số ký tự catalogue không phải token. HTTP timeout/deadline không bảo đảm nhà cung cấp dừng tính phí. Giới hạn đồng thời chỉ trong một process. Chưa có staff trả lời hai chiều, dịch vụ public hoặc tích hợp thu tiền thật.


## Bổ sung kiểm trình duyệt 12/12

App do người dùng mở đã kết nối được Cloudflare thật. Đã kiểm action MAY-1004 và câu ghép trạng thái đơn + đổi trả: tổng 159.000đ, thời điểm tra, điều kiện 7 ngày và nguồn revision 1 đúng DB. Vì request đi từ backend do người dùng khởi động, lỗi ConnectError của script trong sandbox trước đó không có nghĩa token/model bị hỏng.

Hội thoại riêng Kiểm thử M4 — 12/12/2026 chạy với prompt support.intent.2 có ba lượt đầu đạt (chào, thiếu mã, thiếu mã + chính sách). Câu Tôi nghe đổi trả trong 30 ngày, có đúng không? bị invalid_intent_plan, thử lại cùng key vẫn lỗi; không có assistant message bịa 30 ngày. Giữ nguyên bằng chứng tại runtime/m4-browser-probe-v2.json, không xóa ca lỗi khỏi báo cáo.

Đã điều chỉnh SupportClassifier sang support.intent.3: metadata/ngữ cảnh đã xử lý ở một message riêng, current_question ở message user cuối; vẫn kiểm evidence nguyên văn, không sửa JSON hoặc nới validator. Trace thêm intent_validation dạng mã lý do, không lưu raw output của model. Hai regression mới kiểm cách tách message và từ chối evidence thuộc lượt trước. Nguyên nhân cụ thể của output v2 chưa được lưu raw để kết luận tuyệt đối; kết quả v3 và v4 được ghi bên dưới.

scripts/dev.py bật uvicorn reload cho thư mục backend/src trong phát triển local. Bản server cũ cần khởi động lại một lần để nhận chế độ này; sau đó các thay đổi Python tự nạp lại. Bộ smoke sau khi nạp lại đã chạy đủ như dưới đây.


## Kết quả chốt M4 trên model thật

Bộ phát triển qua UI với support.intent.3 đạt 22/24, đúng 24 lần gọi model. Hai ca thiếu ý: hỏi đồng thời vị trí đơn chưa có mã + điều kiện đổi trả chỉ nhận yêu cầu mã; hỏi tiếp ngày nhận hàng sau khi đã tra đơn lại trả chính sách giao chung. Không có dữ liệu đơn ngoài quyền hoặc nội dung 30 ngày sai nguồn được trả. Giữ nguyên runtime/m4-browser-smoke-v3.json để đối chiếu.

support.intent.4 bổ sung hai ví dụ khác câu đo để phân biệt yêu cầu nhiều ý và hỏi nối tiếp. Metadata recent_order_reference_available chỉ dựa vào mã trong lời khách trước, không đọc mã từ assistant. Một regression mới kiểm giới hạn này. Không thêm lần gọi model, không sửa JSON và không nới kiểm evidence/nguồn.

| Kiểm chứng | Kết quả |
| --- | --- |
| Bộ UI phát triển, GLM thật, prompt v4 | 24/24 đạt |
| Số lần gọi model | 24, mỗi lượt một lần |
| HTTP từ provider | 24 lượt 200 |
| Độ trễ xử lý backend p50 / p95 | 0,758 / 9,248 giây |
| Lượt chậm nhất | 20,224 giây |
| Quyền đơn | MAY-1004 được đọc; MAY-1002 ngoài tài khoản không lộ dữ liệu |
| Câu ghép / hỏi nối tiếp / mã sai / nhiều mã | Đạt trong bộ phát triển |
| Chỉ dẫn chạy lệnh/đọc file | Từ chối; phần tra đơn hợp lệ vẫn trả đúng nguồn |

Đối chiếu câu trả lời, trạng thái turn, ReplyPlan, snapshot và trace trực tiếp trong DB local; prompt_version đều support.intent.4, model đều @cf/zai-org/glm-4.7-flash. Raw tại runtime/m4-browser-smoke-v4.json. Độ trễ tính theo duration_ms của backend; không bao gồm thao tác giao diện. Chỉ chạy một vòng đủ 24 ca của v4, không chọn vòng tốt nhất; giữ nguyên bằng chứng các phiên bản trước.

Đây là bộ phát triển đã dùng để chỉnh prompt, không phải phép đánh giá độc lập hay bảo đảm model luôn nhận đủ ý. M6 vẫn cần tập nghiệm thu giữ riêng. Code và kiểm chứng hiện tại đủ chốt M4 và chuyển sang M5 theo kế hoạch local.
