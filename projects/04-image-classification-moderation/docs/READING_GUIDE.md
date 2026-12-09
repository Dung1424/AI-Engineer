# Học repo 04 theo đường đi của một ảnh

## Trước khi đọc code

Mở ảnh hoa, so nhãn model với thứ bạn nhìn thấy. Trong lần kiểm này, model xếp atisô đứng đầu dù ảnh là bông hoa. Bạn vẫn có thể đặt category thủ công là Hoa; nhãn model ban đầu được giữ nguyên. Đây là ví dụ thực tế về sự khác nhau giữa inference và quyết định nghiệp vụ.

Chọn tiếp ảnh tối và ảnh mờ. Đặt ba câu hỏi: **ảnh có gì, ảnh có vấn đề kỹ thuật gì, và ai quyết định ảnh được dùng?** Không gộp ba câu trả lời thành một trường `safe=true`.

## Thứ tự đọc code

Các đường dẫn backend tính từ `backend/src/image_review/`.

| Bước | File | Cần hiểu |
| --- | --- | --- |
| 1 | `domain/schemas.py` | Prediction khác Safety, Signal và decision thế nào |
| 2 | `providers/image_worker.py` | Bytes ảnh → ảnh canonical → số đo → model → snapshot |
| 3 | `providers/classifier.py` | Load trọng số, preprocess, batch, eval/inference_mode và top-k |
| 4 | `domain/policy.py` | Dùng số đo/điểm/status tạo tín hiệu; không tự approved |
| 5 | `services/analysis.py` | Vì sao dùng process riêng, timeout, semaphore và finally release |
| 6 | `services/images.py` | Theo upload, review, reanalyze, export |
| 7 | `repositories/images.py` và `models.py` | Đọc/ghi DB theo owner, revision, snapshot, giao dịch ngắn |
| 8 | `api/routes.py`, `main.py` | Từ HTTP tới service và cách lắp các lớp |
| 9 | `frontend/src/composables/useImages.ts` | Bản nháp, busy/loading, 409 và tránh thay ảnh khi còn draft |
| 10 | `AnalysisPanel`, `ReviewForm`, `HistoryPanel` | Điểm model, thao tác người dùng và snapshot cũ được hiện riêng |

## Theo một lần bấm thật

Chọn mẫu hoa → `api.sample('flower')` → route POST sample → service đọc fixture → analyzer gọi worker → Pillow chuẩn hóa → MobileNet tạo 1.000 logits → softmax/top 5 → domain tạo signals → repository lưu ảnh/analysis/event → response → useImages tạo draft → inspector hiển thị.

Khi bấm Lưu quyết định, không chạy model lại. Request gửi các trường review và revision. Repository kiểm revision, cập nhật current state và ghi event. Nhờ vậy model snapshot không bị sửa để khớp quyết định người dùng.

## Các ý PyTorch cần hiểu vừa đủ

`weights=None` chỉ tạo kiến trúc mạng, chưa biết phân loại. Repo nạp state_dict từ file có hash đúng; không chạy model random để giả có kết quả. `weights.transforms()` lấy đúng resize/crop/normalize của bộ trọng số. Tensor sau thêm batch có dạng `[1, 3, 224, 224]`.

`eval()` chuyển hành vi các lớp như BatchNorm sang suy luận; `inference_mode()` tắt việc ghi đồ thị gradient. Hai việc khác nhau và đều cần khi phục vụ model này. `softmax` tạo phân phối giữa các lớp mà model biết, không đo xác suất đúng ngoài đời. `topk(5)` chỉ lấy 5 lớp đứng đầu, tổng điểm của chúng không bắt buộc bằng 1.

## Bài thực hành

1. Đọc top 5 và giải thích vì sao ảnh hoa vẫn có thể được gán atisô/tổ ong. Thử chụp chủ thể ở giữa và ngoài mép để quan sát crop.
2. So ảnh gốc, tối và mờ; ghi brightness/sharpness, nhãn và điểm. Đừng sửa nhãn sai trong báo cáo để làm kết quả đẹp.
3. Tự đổi quality policy, tăng version hoặc ghi rõ thay đổi. Phân tích lại ảnh và xem snapshot cũ vẫn còn nguyên.
4. Thêm một nhãn tiếng Việt cho class chưa có trong mapping. Đây chỉ là dịch nhãn, không phải train hoặc sửa dự đoán.
5. Mở cùng ảnh ở hai cửa sổ, lưu quyết định ở cửa sổ đầu rồi thử lưu ở cửa sổ cũ. Phải gặp 409 và giữ draft.
6. Thử phân tích lại đồng thời với duyệt ở cửa sổ khác. Kết quả inference cũ không được ghi đè quyết định mới.
7. Upload một PNG trong suốt và ảnh có EXIF xoay. So ảnh canonical, kích thước và việc metadata không được giữ.
8. Đọc adapter safety khi model chưa bật: score phải null, signals phải nói chưa đánh giá. Không thay null bằng 0.

Nếu muốn train model riêng, phần tiếp theo là dữ liệu có nhãn, taxonomy, split theo nguồn chụp và đánh giá độc lập. Repo này phục vụ inference và review; chưa có script fine-tune hoặc tự học từ quyết định người dùng.
