# Đọc code theo luồng sử dụng

Đọc từng luồng và đặt breakpoint ở nơi đổi trách nhiệm. Chưa cần đọc mọi file từ đầu đến cuối. Các đường dẫn dưới đây mở đúng code của repo này.

## 1. Khởi động ứng dụng

[scripts/dev.py](../scripts/dev.py) kiểm cổng, gọi CLI nâng schema, khởi động API và đợi readiness trước khi chạy Vite. [main.py](../backend/src/signal_lab/main.py) ghép Settings → database → Store → TrainingPipeline → JobManager → WorkspaceService. Lifespan kiểm migration, xử lý job mồ côi và đóng tài nguyên.

Đọc [config.py](../backend/src/signal_lab/config.py), [database.py](../backend/src/signal_lab/database.py), [cli.py](../backend/src/signal_lab/cli.py) để phân biệt cấu hình, tạo kết nối và thay đổi schema. Migration chạy trước API, không rải câu lệnh tạo bảng vào từng endpoint.

## 2. Nhập CSV và xem nguồn

[UploadDialog.vue](../frontend/src/components/UploadDialog.vue) giữ file và tên nếu gửi lỗi. [useLab.ts](../frontend/src/composables/useLab.ts) gọi [api.ts](../frontend/src/services/api.ts), rồi mở dataset trả về. API route chuyển yêu cầu sang service; [dataset.py](../backend/src/signal_lab/providers/dataset.py) kiểm nguồn và tạo hash; [store.py](../backend/src/signal_lab/repositories/store.py) mới lưu dữ liệu.

Theo một dòng nguồn: timestamp gốc có offset → kiểm calendar → chuyển UTC → kiểm thứ tự/lag → JSON chuẩn hóa → hash. Khi xem tab dữ liệu, endpoint chỉ trả 25 dòng một trang; không gửi toàn bộ artifact cho trình duyệt.

## 3. Bấm huấn luyện

Đọc `submitTraining` trong composable: request key được tạo cho một thao tác, giữ nguyên khi chưa biết server đã nhận chưa. Nếu đã có ACK thì không gửi train lại chỉ vì GET theo sau lỗi.

Đi qua [routes.py](../backend/src/signal_lab/api/routes.py) → [workspace.py](../backend/src/signal_lab/services/workspace.py) → Store đặt run → [jobs.py](../backend/src/signal_lab/services/jobs.py). [pipeline.py](../backend/src/signal_lab/providers/pipeline.py) quản lý process và timeout, [worker.py](../backend/src/signal_lab/providers/worker.py) chạy tác vụ cụ thể.

Đây là lý do không gọi trực tiếp `forest.fit()` bên trong endpoint: HTTP cần nhận run id và đọc tiến độ, còn vòng đời công việc và lỗi cần được quản lý riêng. Bản này vẫn dùng scheduler trong process, chưa có queue bền vững đa máy.

## 4. Hiểu thuật toán ở đúng file

[evaluation.py](../backend/src/signal_lab/domain/evaluation.py) có split, regression metrics và confusion matrix. Tự tính ví dụ MAE trước rồi đọc hàm tương ứng. Kiểm trường hợp target hằng số và nhãn trống.

[model.py](../backend/src/signal_lab/providers/model.py) có ba nhóm việc:

1. `train`: tạo X/y, lấy chỉ số từng tập, fit baseline/RF, chọn validation; fit Isolation Forest trên bốn feature train; tính threshold và chấm điểm. Cuối cùng đóng gói report, scored rows và artifact.
2. `load_bundle`: kiểm byte hash/phiên bản trước deserialize rồi kiểm metadata trong bundle.
3. `predict`: đọc feature theo đúng thứ tự đã lưu, dự đoán, chấm bất thường và mô tả chênh lệch với thống kê train.

Không trộn hai feature list: hồi quy dùng bảy cột, bất thường dùng bốn. Trong `train`, thử chỉ ra dòng nào sử dụng incident: chỉ phần đối chiếu metrics, không ở `.fit()` hoặc lựa chọn ngưỡng.

## 5. Đọc kết quả và đối chiếu

[EvaluationPanel.vue](../frontend/src/components/EvaluationPanel.vue) hiển thị report server đã tính. [ScoreTable.vue](../frontend/src/components/ScoreTable.vue) phát sự kiện lọc bằng cả split và mode. [TimeSeriesChart.vue](../frontend/src/components/TimeSeriesChart.vue) vẽ các điểm của trang đang mở khi xem toàn bộ dòng; không nối các điểm chỉ còn sau lọc cảnh báo như thể chuỗi liên tục.

Thứ tự chia tập hiển thị được đặt rõ train → validation → test, không phụ thuộc thứ tự khóa JSON. Khi polling đang đợi, đổi dataset/run không được để phản hồi cũ ghi đè kết quả mới. Composable dùng token để loại phản hồi lỗi thời.

Review gửi `revision` đã đọc; Store kiểm revision trước ghi. Conflict trả 409 và giữ bản nháp trên giao diện. Đối chiếu thủ công không sửa nhãn incident hoặc metrics gốc.

## 6. Dự đoán và lịch sử

[PredictionPanel.vue](../frontend/src/components/PredictionPanel.vue) nhận form bảy feature. Backend dùng run id đã chọn, không tự chọn run mới nhất. Khi form thay đổi sau khi suy luận, kết quả vẫn gắn input snapshot đã lưu; người học có thể mở chi tiết để đối chiếu.

Lần lượt tìm: kiểm ready → tìm request cũ → tải bundle → infer ngoài transaction → lưu kết quả và kiểm trùng lần nữa. Sau đó GET run trả lịch sử dự đoán, không trả artifact BLOB.

## Đọc test để hiểu hợp đồng

| Test | Điều được bảo vệ |
| --- | --- |
| [test_dataset.py](../backend/tests/test_dataset.py) | Nguồn sai schema, thời gian, lag, số không hợp lệ; hash chuẩn hóa |
| [test_model.py](../backend/tests/test_model.py) | Fit thật, feature whitelist, độc lập nhãn/test, roundtrip artifact, threshold |
| [test_workflow.py](../backend/tests/test_workflow.py) | Chủ sở hữu, lifecycle, idempotency, CAS review, export, cascade, failure |
| [test_pipeline.py](../backend/tests/test_pipeline.py) | Worker quá thời gian được dừng |
| [useLab.test.ts](../frontend/src/composables/useLab.test.ts) | Retry đúng payload, giữ phiên bản, ngăn phản hồi cũ và giữ bản nháp |

Bài tự làm: vẽ luồng một yêu cầu dự đoán, ghi rõ nơi dùng CPU, nơi giữ khóa DB và nơi có thể retry an toàn. Đối chiếu với [kiến trúc](ARCHITECTURE.md) sau khi tự làm.
