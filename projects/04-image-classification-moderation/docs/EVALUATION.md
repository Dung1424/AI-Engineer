# Đánh giá model và workflow

## Kết quả quan sát trên bốn ảnh mẫu

Ngày 08/12/2026, PyTorch CPU/macOS arm64, model MobileNetV3 Small ImageNet-1K, ảnh sau chuẩn hóa JPEG:

| Ảnh | Nhãn top 1 gốc | Điểm xấp xỉ | Cách hiểu |
| --- | --- | --- | --- |
| Hoa gốc | `artichoke` | 45,4% | Sai với bông hoa đang nhìn thấy; không sửa kết quả để làm báo cáo đẹp |
| Công trình kiến trúc | `monastery` | 28,0% | Các lớp công trình gần nhau; điểm đầu thấp, cần xem lại nhãn |
| Hoa giảm sáng | `brain coral` | 29,9% | Chất lượng đổi khiến nhãn thay đổi; có tín hiệu ảnh tối |
| Hoa làm mờ | `croquet ball` | 11,6% | Model rất thiếu chắc chắn; có tín hiệu ít biên/chi tiết |

Giữ đầy đủ top 5 và số đo tại `backend/runtime/evaluation.json`. Đây là các ví dụ minh họa giới hạn, không phải bộ kiểm định độ chính xác.

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Script kiểm 4/4 pipeline chạy được với model thật, hai biến thể phát tín hiệu chất lượng mong đợi và safety không bị suy thành an toàn khi chưa bật. **4/4 không phải tỷ lệ phân loại đúng**; không có phép chấm nhãn ground truth trong báo cáo đó. Hai biến thể cùng một ảnh gốc cũng không thể coi là ảnh test độc lập.

## Kiểm thử phần mềm

Backend có kiểm giải mã/EXIF xoay/metadata/alpha, ảnh động/format lỗi, quality policy, provider thiếu model, timeout/slot, phân vùng owner cho bytes và snapshot, kiểm size, duyệt/lịch sử/export, chống upload trùng, reanalyze giữ snapshot và hai writer cùng revision. Một smoke test dùng model thật nếu đã chuẩn bị trọng số, kiểm shape/top-k/điểm và việc reanalyze dùng nguyên bytes canonical; không khẳng định nhãn đầu là đúng.

Frontend kiểm điểm gốc không bị đổi thành confidence đúng, thiếu safety không hiện an toàn, escape nhãn HTML, form review có lý do/xác nhận, giữ draft khi lỗi revision, lưu state đúng và hiển thị lỗi upload trong dialog.

Số test/build đã chạy ghi tại [ENVIRONMENT.md](ENVIRONMENT.md). Test nghiệp vụ dùng provider giả lập để cô lập database/luồng; không dùng chúng làm bằng chứng model đạt accuracy cao. Test score NSFW giả lập chỉ kiểm routing/policy, không thay đánh giá model NSFW thật.

## Đánh giá cần làm cho ứng dụng thật

| Mục tiêu | Dữ liệu và thước đo phù hợp |
| --- | --- |
| Phân loại ảnh của sản phẩm | Taxonomy rõ, ảnh có nhãn, top-1/top-k, macro F1 và confusion matrix theo lớp |
| Ngoài phân phối | Ảnh không thuộc taxonomy, đánh giá abstention/unknown; softmax đơn lẻ chưa đủ |
| Nội dung nhạy cảm | Bộ ảnh có quyền dùng, rubric rõ, precision/recall từng loại, false positive/negative, calibration và ngưỡng review |
| Chất lượng ảnh | Nhãn chất lượng do người đánh giá, nhiều camera/kiểu ảnh, hiệu chỉnh ngưỡng tránh ảnh nền phẳng bị báo mờ |
| Người duyệt | Thời gian xử lý, tỷ lệ sửa nhãn, bất đồng giữa người duyệt, lỗi còn sót |
| Phục vụ model | Latency, RAM, timeout và hành vi khi worker/model lỗi |

Tách theo ảnh gốc/nguồn chụp/người đăng. Không đưa ảnh gốc vào train và bản crop/blur của nó vào test để rồi coi kết quả là độc lập. Feedback người dùng không tự trở thành nhãn sạch nếu chưa rà soát.

Chưa đánh giá model NSFW, chưa có dataset bạo lực/bản quyền hoặc metric tổng quát kiểm duyệt. Không có số accuracy giả định cho các phạm vi đó.
