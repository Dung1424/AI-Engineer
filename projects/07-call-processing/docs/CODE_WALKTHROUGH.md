# Đọc code theo từng thao tác

Đọc sau [bài nền tảng](LEARNING_GUIDE.md). Không cần mở toàn bộ file cùng lúc. Mỗi vòng dưới đây nối một hành động UI với endpoint, quy tắc và dữ liệu cuối cùng.

## 1. Mở ứng dụng

`scripts/dev.py` kiểm cổng và dependency, chạy `call-notes init-db`, mở uvicorn một worker rồi Vite. `config.py` đọc biến `CALL_`, `main.py` tạo repository/pipeline/manager/service rồi nối route. Lifespan kiểm migration và đánh dấu job dở dang.

Trong Vue, `App.vue` dùng `useCalls()`, `onMounted(load)` gọi `GET /api/workspace`. API trả thư viện, mẫu và trạng thái FFmpeg/Whisper/Ollama. `services/api.ts` giữ giao thức HTTP; composable giữ state; component trình bày. Nhãn “Ollama chưa sẵn sàng” dựa trạng thái backend, không tự giả một kết quả LLM để UI có dữ liệu.

## 2. Chọn một mẫu hoặc upload

Mẫu: `chooseSample()` → `useCalls.sample()` → `POST /api/samples/vietnamese` → `CallService.sample()` → đọc WAV/JSON đóng kèm → `normalize_audio()` → `CallRepository.add()`.

Upload: `UploadDialog.vue` → multipart `title/file` → `/api/calls/upload` → `CallService.upload()` → cùng bước chuẩn hóa và lưu. Không lưu đường dẫn file phía người dùng vào database. File lỗi hoặc quá giới hạn trả thông báo có mã lỗi; form giữ file/title để bạn sửa hoặc thử lại.

Xem `providers/audio.py` để thấy validation trước và sau decode. Xem `repositories/calls.py:add` để hiểu vì sao unique hash theo owner ngăn import trùng nhưng không chia sẻ bản ghi giữa hai phiên khác nhau.

## 3. Bấm chép lời

`startJob('transcribe')` tạo UUID không dấu gạch, gửi revision/provider/language. Nếu mạng lỗi trước khi nhận ACK, `pendingJob` giữ nguyên lệnh và ID cho nút xác nhận lại. Nếu đã nhận ACK mà GET detail lỗi, không giữ lệnh POST để gửi lại vô tình.

Backend đi qua `CallService.start_job()` → kiểm replay/nhà cung cấp → `reserve_job()` → `JobManager.submit()`. Không gọi model trong route. `execute()` claim job, `CloudflarePipeline.run()` gọi `transcribe_cloudflare()` ngay trong worker thread; token chỉ nằm trong bộ nhớ.

`transcribe_cloudflare()` gửi WAV chuẩn hóa tới Cloudflare Whisper, loại các câu Whisper tự bịa ở cuối file rồi tạo segments. Manager validate lần nữa và `complete_job()` kiểm revision trước khi commit. Nếu job được tạo với `auto_summarize`, manager đặt tiếp job phân tích ngay sau khi chép lời thành công. Nhờ vậy lỗi mạng hoặc output sai không biến thành dữ liệu thành công.

UI poll GET detail mỗi giây khi có queued/running, dừng sau hoàn tất. Biến sequence ngăn phản hồi GET cũ ghi đè bản ghi vừa chọn. Poll lỗi thì hiện lỗi và chờ người dùng tải lại, không tự tuyên bố model đã thất bại khi chưa đọc được server.

## 4. Sửa chữ và tạo ghi chú

`startEdit()` sao chép từng segment, không sửa trực tiếp nguồn reactive. `saveEdit()` chỉ gửi id/text cùng revision đã chụp. `CallService.edit()` kiểm IDs/thứ tự, giữ timestamp và chuyển repository tạo version mới. Nếu revision sai, API trả 409 và UI vẫn giữ bản nháp.

Phân tích dùng cùng job pipeline nhưng input là segments nguồn. `summarize_cloudflare()` gửi bản chép tới Cloudflare Llama 3.1 theo schema, thử lại một lần nếu JSON dở, làm sạch từng trích dẫn (`_snap_quote`) rồi điền các trường thiếu bằng luật dự phòng trong `domain/call_rules.py`. `infer_speakers()` kết hợp gợi ý của LLM, từ khóa vai trò và khoảng ngắt giữa các đoạn để gán Nhân viên/Khách. Kết quả đi qua `validate_report()` để kiểm quote, source ID và thông tin assignee/due.

Muốn thay provider, bắt đầu từ contract `CloudflarePipeline.run()` và cấu trúc `ReportContent`, không đưa HTTP model vào component. Hãy viết kiểm thử provider lỗi/malformed trước khi bật nó trên UI.

## 5. Đối chiếu và xem lịch sử

`NotesPanel.vue` emit segment ID → `App.vue:seek()` chọn đúng đoạn của transcript đang hiển thị, đổi tab, tua audio và bôi đoạn. Nếu trình duyệt chưa cho phát, UI nhắc bấm play.

`saveReview()` gửi report ID, revision đã chụp, status/note. Repository chỉ cho review report mới nhất của nguồn hiện hành. Lịch sử gọi `snapshot(report_id=...)`; repository tìm version từ chính report thay vì lấy current_version. Export cũng dùng snapshot này.

Tìm `transcript` và `report` computed trong `useCalls.ts`: snapshot có report null thì phải hiển thị null, không fallback report hiện tại. Đây là chi tiết nhỏ nhưng tránh gắn nhầm nguồn.

## 6. Đọc kiểm thử để hiểu điều kiện biên

| File | Điều cần chú ý |
| --- | --- |
| `backend/tests/test_workflow.py` | Sửa nguồn, replay cùng key, active job, lỗi giữ kết quả cũ, dùng chung `local-workspace`, review CAS, cascade |
| `backend/tests/test_audio_and_grounding.py` | FFmpeg thật, range, quá duration, quote/assignee/due và timestamp sai |
| `backend/tests/test_call_qa_upgrades.py` | Truy cập trực tiếp `local-workspace` + audit trail `review_events`, Cloudflare ASR/LLM qua HTTP giả, QA Scorecard, cảm xúc, che PII, gán vai trò, tự xử lý sau upload & sau khi sửa bản chép |
| `frontend/src/composables/useCalls.test.ts` | Bản nháp, lịch sử, stale poll, ACK/retry |
| `frontend/src/components/NotesPanel.test.ts` | Escape văn bản và click citation |
| `scripts/evaluate.py` | Model thật trên mẫu giọng máy, khác với test fake pipeline |

Bài tự làm: lần theo một `request_id` từ Vue xuống job trong DB, rồi giải thích tại sao `revision` thay đổi dù số phiên bản bản chép không tăng khi chỉ tạo ghi chú.
