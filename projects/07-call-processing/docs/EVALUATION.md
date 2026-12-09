# Đánh giá và bằng chứng chạy thật

Lần kiểm ngày **09/12/2026** trên macOS Apple Silicon, Python 3.9.6; Whisper base CPU hai thread, FFmpeg 9.0.1. Script `scripts/evaluate.py` chạy qua FastAPI TestClient, database tạm có migration và worker subprocess thật. Không dùng fake ASR trong phép đo này.

## Kết quả hai mẫu

| Mẫu giọng máy | Audio | Đoạn ASR | WER | Thời gian ASR | Baseline |
| --- | --- | --- | --- | --- | --- |
| Việt | 14,604 giây | 4 | 0,1316 | 15,073 giây | 2,058 giây |
| Anh | 12,660 giây | 2 | 0,0000 | 6,926 giây | 1,844 giây |

Thời gian đo ở job gồm mở subprocess và tải model, không phải benchmark throughput. Kết quả thay đổi theo máy, cache và phiên bản dependency.

WER tính sau NFKC, chữ thường, bỏ dấu câu và tách khoảng trắng. Việt: 38 đơn vị nguồn, 5 phép chỉnh sửa → `5/38 ≈ 0,1316`. Đây là cách chấm đơn giản, chưa tách từ tiếng Việt. Anh WER 0 chỉ có nghĩa đúng theo quy tắc chấm trên **một audio ngắn**.

Ví dụ lỗi tiếng Việt đã quan sát:

| Tham chiếu tự viết | Whisper trả |
| --- | --- |
| “hôm qua” | “hôn qua” |
| “mã vận đơn” | “mỡ vận đơn” |
| “gửi thông tin qua email” | “người thông tin quả email” |
| “chiều mai” | “chiều máy” |

Sai một từ hẹn gọi có thể ảnh hưởng nghiệp vụ dù phần còn lại đọc khá giống. UI vì vậy cho nghe/sửa và không tự suy ra thời hạn chuẩn từ ASR.

Hai mẫu là câu hư cấu tổng hợp bằng gTTS/Google, không phải tập cuộc gọi thật. Chưa đo giọng vùng miền, tiếng ồn, crosstalk, số điện thoại, dữ liệu dài hoặc nhiều người nói. Không kết luận độ chính xác chung của Whisper hoặc so sánh chất lượng toàn bộ Việt/Anh từ bảng này.

## Những hành vi toàn luồng đã kiểm

Script thêm mẫu với nguồn reference v1 → tạo baseline từ v1 → chạy Whisper tạo v2 → xác nhận report hiện hành trống → tạo baseline từ v2 → mở report cũ và xác nhận nó vẫn đi với reference v1. Việt trả 3 ý chính/2 ứng viên việc; Anh trả 2 ý chính/1 ứng viên việc. Số lượng không phải thước đo chất lượng.

Checkpoint có checksum, transcript/report có fingerprint và version. Bản kết quả lần chạy được lưu cùng tài liệu tại `evaluation-snapshot.json`; chạy lại script ghi file runtime riêng, không tự thay bản snapshot đã ghi nhận.

## Kiểm thử tự động khác với đánh giá model

Pytest kiểm transaction, owner scope ở cả audio/export, correction tạo version mới, report nguồn cũ, CAS, replay idempotency, job active/failure/interrupted, xóa cascade, upload/range và ràng buộc quote. Phần đọc/chuẩn hóa âm thanh dùng FFmpeg thật. Phần job nghiệp vụ dùng pipeline giả để nhanh và có thể mô phỏng lỗi chủ động.

Vitest kiểm state Vue: giữ bản nháp khi 409, copy dữ liệu reactive, snapshot nguồn cũ, polling dừng đúng lúc, bỏ phản hồi cũ và retry giữ request ID; component kiểm escape và click citation. Build kiểm TypeScript/Vue và bundle. Lần kiểm này: **25 pytest, 12 Vitest frontend, 32 Vitest trang học** đều qua, hai frontend build thành công.

Kiểm trực tiếp trên Chrome: thêm mẫu Việt → tạo report nguồn v1 → chạy Whisper tạo v2 → hiệu chỉnh thành v3 → tạo report từ v3 → mở report v1 và click citation thấy đúng bản tham chiếu v1 → lưu đối chiếu hiện hành. Nút nghe tua tới mốc và phát audio; viewport 390 px có document width 390 px, nút Thư viện chuyển tới danh sách, chọn bản ghi trở về nội dung. Không có lỗi console trong tab đã kiểm. Đây là kiểm thao tác ứng dụng, không thay cho người nghe đánh giá chất lượng audio.

Ollama chỉ kiểm bằng MockTransport: schema, timeout, model thiếu, output dở, JSON lỗi và quote sai. **Chưa có inference Ollama thật** do không khởi động được service trong giới hạn quyền filesystem đã nêu ở [MODEL_SETUP](MODEL_SETUP.md).

## Trước khi áp dụng cho cuộc gọi thật

Lập tập test đại diện và có bản chuẩn do người nghe; tách dữ liệu phát triển với test. Đo WER theo nhóm môi trường và kiểm riêng tên, số, thời gian. Với ghi chú, chấm độ đầy đủ, sai ý, bịa việc, nhầm “sẽ làm”/“đã làm”, quote và nguồn; đo thời gian người dùng sửa lại. Thêm ca im lặng, phủ định, hứa hẹn chưa chắc chắn và chỉ dẫn độc hại nằm trong lời thoại. Kiểm nghiệm người nói cần một module/dataset riêng; hiện repo không làm diarization.
