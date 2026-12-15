# Báo cáo cải tiến hỏi đáp tài liệu dài

Ngày 14/12/2026. Tài liệu thử là cẩm nang coworking tổng hợp dài 44.774 ký tự, được phép gửi tới Cloudflare. Các số dưới đây mô tả từng lượt chạy; không phải cam kết chất lượng trên mọi tài liệu.

## Vì sao trước đây có câu thiếu thông tin hoặc chậm?

Chia đoạn theo độ dài có thể tách điều kiện khỏi bảng giá hoặc ví dụ. Tìm bằng cosine đơn thuần đôi khi ưu tiên đoạn cùng chủ đề nhưng thiếu mốc giờ, tên phòng hoặc ngoại lệ. Model còn có thể trả cờ từ chối kèm lời giải thích trong claims, không khớp hợp đồng output. Ngoài ra có lỗi embedding và timeout từ provider.

## Đã thay đổi gì?

- File mới chia theo tiêu đề và ranh giới đoạn/câu, giữ vị trí nguyên văn. Cẩm nang này tạo 95 đoạn với cách chia mới.
- Với dữ liệu đã tải lên, giữ nguyên 79 đoạn, mã nguồn trích dẫn và lịch sử. Bổ sung đường dẫn tiêu đề khi đọc và lập chỉ mục lại; không tự chia lại nguồn cũ.
- Kết hợp tìm theo ý nghĩa với BM25 để giữ được tên phòng, số và giờ; RRF gộp hai danh sách xếp hạng. Lấy thêm tối đa hai đoạn liền kề trong đúng phạm vi nguồn đã chọn, giới hạn context 5.000 ký tự.
- Backend cấp mã cho từng câu nguồn. Model chọn mã; backend tự lấy quote nguyên văn và kiểm nguồn trước khi lưu. Cờ từ chối luôn loại toàn bộ claims/citations.
- Chuyển mặc định sang Qwen 3.8 27B, reasoning thấp, prompt v5 sau các ca đối chứng. Không tự chuyển model khi lỗi.
- Cache vector câu hỏi tối đa 5 phút; không cache câu trả lời hoặc bỏ kiểm quyền. Giao diện hiển thị thời gian chờ và chi tiết embedding, xếp hạng, gọi AI.
- Chỉ mục cẩm nang trong tài khoản đang dùng đã được xây lại với đường dẫn tiêu đề; nguồn và lịch sử được giữ nguyên.

## Kết quả có thể kiểm lại

| Lượt chạy model thật | Bố cục nguồn | Kết quả bộ kiểm | Lỗi API |
| --- | --- | --- | --- |
| Qwen, prompt v4, toàn bộ | 95 đoạn mới | 15/22 | 7: 4 timeout, 2 grounding, 1 embedding |
| Qwen, prompt v5, tập trung | 79 đoạn cũ | 5/5 | 0 |
| Qwen, prompt v5, toàn bộ | 79 đoạn cũ | 22/22 | 0 |

Lượt v5 toàn bộ kết thúc lúc 18:35 ngày 14/12/2026 (giờ Việt Nam). Bộ kiểm gồm câu trả lời có nguồn, điều kiện ranh giới giờ, câu nhiều thông tin gây nhiễu và câu cần từ chối. Đã đọc lại các câu trả lời; ví dụ đến muộn vẫn kết thúc 15:30, hủy trước 5 giờ 59 phút không hoàn tiền, không tự suy ra mật khẩu Wi-Fi hoặc lịch trống trực tiếp.

22/22 là kết quả bộ hồi quy đã biết, có kiểm từ khóa và quyết định từ chối. Có câu trả lời đúng từ khóa nhưng chưa lấy trúng đoạn gold được gắn nhãn (long-21); câu chống chỉ dẫn long-20 từ chối an toàn nhưng chưa truy xuất trúng đoạn gold. Vì vậy không gọi đây là Recall@k=100%, chứng minh mọi claim đúng hoặc holdout độc lập. M6 vẫn mở.

| Độ trễ lượt v5 toàn bộ | Giá trị |
| --- | --- |
| Trung vị HTTP mỗi câu | 10,03 giây |
| P95 thực nghiệm của 22 câu | 30,72 giây |
| Câu chậm nhất | 37,67 giây |
| Xây chỉ mục trong phép thử | 10,17 giây |

Tốc độ vẫn chưa đều. Không thể dùng hai lượt khác model/prompt/bố cục để kết luận hệ thống nhanh hơn theo tỷ lệ cụ thể. Thời gian nhận HTTP headers còn gộp mạng, proxy, thời gian chờ và xử lý phía provider; chưa tách được từng thành phần. Qwen có giá niêm yết cao hơn GLM trước đây; thay đổi này ưu tiên chất lượng ca điều kiện, chưa phải tối ưu chi phí.

## Bằng chứng và tái chạy

- [Toàn bộ v5 trên nguồn cũ](evaluations/long-v5-qwen-legacy-full.json)
- [Tập trung v5](evaluations/long-v5-qwen-legacy-focused.json)
- [Toàn bộ Qwen v4, gồm các lỗi](evaluations/long-v4-qwen-structured-full.json)
- [Lượt GLM v3 trước đó](evaluations/long-v3-glm-structured-first.json)
- [Đối chứng Llama, không được chọn](evaluations/long-v4-llama-legacy-focused.json)

Mỗi JSON ghi cấu hình, hash fixture/code, câu trả lời, nguồn và thời gian. Các kết quả trước vẫn giữ nguyên, kể cả lỗi và câu trả lời sai. Phép kiểm từ khóa đã được sửa để không coi chuỗi 0% nằm trong 50% là đáp án đúng; không dùng điểm proxy lịch sử thay cho đọc ngữ nghĩa.

Chạy từ gốc repo 02:

    backend/.venv/bin/python scripts/evaluate_long.py --layout legacy
    backend/.venv/bin/python scripts/evaluate_long.py --layout structured

Hai lệnh gọi API thật và dùng quota với tài liệu tổng hợp trong database tạm. Có thể dùng --only long-08 long-11 để kiểm tập trung; báo cáo riêng không ghi đè toàn tập.

## Xác minh và bản đang mở

71 test backend, 20 test frontend, 113 test app học đã qua; frontend và app học build thành công. Các test này kiểm hành vi code; không thay đánh giá model trên dữ liệu độc lập.

Bản cập nhật đang chạy tại [127.0.0.1:5177](http://127.0.0.1:5177), API 8012, dùng cùng tài khoản và database. App học tại [127.0.0.1:5176](http://127.0.0.1:5176). Tiến trình cũ ở 5175/8011 chưa được khởi động lại vì hệ điều hành từ chối quyền dừng tiến trình; trang 5175 vẫn có thể phục vụ backend cũ. Đây là cổng kiểm tra tạm; lệnh chạy thông thường trong README vẫn dùng 5175/8011.

Chưa hoàn tất: holdout độc lập, kiểm tải, SLO độ trễ, OCR, neural reranker, queue/circuit breaker và hạ tầng nhiều instance.
