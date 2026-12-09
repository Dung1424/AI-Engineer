# Đánh giá gợi ý và đọc kết quả đúng cách

## 1. Hai nhóm kiểm tra khác nhau

**Đúng luồng:** state/revision, lọc mục đã thích/ẩn, chống gửi trùng, không lấy nhầm lịch sử phiên khác, score bằng tổng thành phần. Dùng test có kết quả xác định.

**Chất lượng gợi ý:** tài nguyên người dùng tương tác sau này có được đưa vào danh sách trước đó không. Cần split đúng thời gian và so với baseline. Test luồng đạt không có nghĩa model gợi ý tốt cho người dùng thật.

## 2. Thiết kế đánh giá ở repo

Mốc toàn cục `2026-02-01T00:00:00Z`; fit từ **348 tương tác trước mốc**. Metadata catalog được giả định có trước mốc. Tập **132 tương tác tương lai** của 72 hồ sơ chỉ để tạo tập tài nguyên liên quan cần tìm.

Mỗi hồ sơ có một lượt đánh giá ở mốc: lịch sử đầu vào là toàn bộ phần trước mốc, ground truth là tập item tương lai chưa thấy trong lịch sử đó. Không cập nhật hồ sơ bằng target đầu tiên trước khi dự đoán target thứ hai. Mọi phương pháp dùng cùng loại trừ item đã xem/thích, cùng catalog, cùng top-k = 5; không sampled negatives.

Tập có 6 item không có tương tác train. 60 hồ sơ đánh giá có ít nhất một cold-item target. Ma trận/count/fingerprint build không thay đổi khi sửa tương tác tương lai; có test kiểm việc này.

## 3. Kết quả chạy thật ngày 09/12/2026

Môi trường: macOS arm64, Python 3.9.6, pandas 2.2.3, scikit-learn 1.6.1, CPU. Tính điểm từ model fit thực tế, không hardcode danh sách gợi ý.

| Phương pháp | Hit@5 | Recall@5 | MRR@5 | Catalog coverage | Cold-item Recall@5 |
| --- | --- | --- | --- | --- | --- |
| Phổ biến | 0,250 | 0,132 | 0,117 | 0,417 | 0,000 |
| Theo nội dung | **0,847** | **0,618** | **0,537** | **1,000** | **0,600** |
| Theo cộng đồng | 0,542 | 0,319 | 0,365 | 0,750 | 0,000 |
| Kết hợp | 0,500 | 0,306 | 0,350 | 0,750 | 0,000 |

Kết luận đúng phạm vi: **content-based tốt hơn các baseline còn lại trên bộ mô phỏng này**. Không kết luận đó là phương pháp luôn tốt nhất hoặc hybrid mặc định tốt hơn vì phức tạp hơn.

Kịch bản sinh dữ liệu có nhóm chủ đề, nên metadata có lợi thế; tập rất nhỏ và không độc lập với người thiết kế. Collaborative không có bằng chứng cho cold item. Hybrid vẫn bị các điểm cộng đồng/phổ biến của item ấm kéo lên trước, nên chưa giải quyết được việc phủ item mới. Các kênh cùng khoảng 0–1 cũng chưa bảo đảm đã được hiệu chỉnh thang điểm tốt.

Mode hybrid mặc định trên UI là công thức **đã cố định để học so sánh**, không phải model được chọn/tối ưu bằng kết quả test này. Muốn chọn model production phải tạo tập phát triển riêng rồi chốt trước khi đánh giá trên tập giữ lại khác.

## 4. Metric nghĩa là gì?

| Metric | Cách tính cho một hồ sơ |
| --- | --- |
| Hit@5 | 1 nếu ít nhất một target có trong 5 gợi ý, ngược lại 0 |
| Recall@5 | Số target lấy được / số target cần tìm |
| MRR@5 | 1 / vị trí target đầu tiên trong top 5; không có thì 0 |
| Catalog coverage | Số item khác nhau được đề xuất trên toàn tập / 24 |
| Cold-item Recall@5 | Recall riêng trên target chưa có tương tác train, tính trung bình trên hồ sơ có cold target |

Hit/Recall/MRR là trung bình theo hồ sơ, không gộp mọi tương tác thành một người lớn. Coverage cao không tự chứng minh mọi mục đều phù hợp; cần đọc cùng độ liên quan.

Một ví dụ: ground truth `{A, B}`, gợi ý `[X, A, Y, Z, W]` cho Hit@5 = 1, Recall@5 = 1/2, MRR@5 = 1/2.

## 5. Chạy lại và đọc báo cáo

Từ thư mục repo:

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Báo cáo JSON tại `backend/runtime/evaluation_report.json`, chứa fingerprint, cutoff, số dữ liệu, metric và vài ví dụ truth/predicted. Không sửa database/profile đang mở. Lệnh trả thành công khi đánh giá chạy được; không đặt một ngưỡng metric tùy ý để biến baseline kém thành “lỗi phần mềm”.

Đọc cùng `scripts/evaluate.py` để biết ground truth, candidate pool, macro average và cold-item metric được tính ở đâu. Nên đối chiếu một vài dòng bằng tay trước khi chỉ tin con số tổng.

## 6. Test hiện có

Lần kiểm hiện tại: **27 test backend**, **11 test frontend** đạt. Learning App **32 test** đạt; cả giao diện repo và Learning App build thành công.

Backend kiểm cold-start, công thức/nguồn giải thích, filtering, content cho item mới, đổi/hoàn tác tín hiệu, gửi trùng sau thao tác khác, reset replay, owner isolation, revision thay đổi trong lúc tính, input/schema/Origin/body, model thiếu, artifact hỏng/lệch dữ liệu, leakage thời gian và chống tăng popularity bằng sự kiện lặp.

Frontend kiểm thứ tự đọc hồ sơ–tính gợi ý, retry giữ request ID, chặn thao tác xung đột, không replay ghi sau lỗi đọc lại, 409 bỏ kết quả cũ, thiếu model không bịa kết quả, score/HTML escaping và tín hiệu đọc/thích riêng.

## 7. Chưa đo gì?

Chưa đo CTR, conversion, thời gian đọc thật, A/B test, exposure bias, diversity/novelty ở cấp phiên, tác động dài hạn hoặc độ trễ p95/tải lớn. Không có exposure log nên không thể suy CTR từ CSV chỉ chứa các tương tác dương.

Bước tiếp theo hợp lý là thu thập một bộ dữ liệu có nguồn/đồng ý phù hợp, định nghĩa mục tiêu nghiệp vụ và exposure, tạo split thời gian train–validation–test, rồi mới chọn hiệu chỉnh thang điểm, ranking hoặc exploration. Không chỉnh liên tục trên tập test đã nhìn.
