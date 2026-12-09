# Dữ liệu, thời điểm quan sát và schema

Hai file trong `backend/data/` do [prepare_samples.py](../scripts/prepare_samples.py) tự tạo bằng seed `202609`. Mỗi file 720 giờ từ 01–30/09/2026, timezone gốc +07:00, có 45 dòng `incident=1`. Không chứa dữ liệu khách hàng hoặc số liệu vận hành thật. Chạy lại generator sẽ tái tạo mẫu; không ghi đè CSV riêng của bạn.

## Các cột

| Cột | Kiểu/giới hạn | Ý nghĩa tại thời điểm quan sát |
| --- | --- | --- |
| `observed_at` | ISO-8601 có timezone, đúng đầu giờ | Thời điểm ra dự đoán |
| `hour` | int 0–23 | Giờ theo offset trong timestamp |
| `day_of_week` | int 0–6 | Thứ Hai=0, Chủ nhật=6 |
| `active_users` | int 0–100000 | Số người dùng đang hoạt động |
| `requests_per_minute` | float 0–1000000 | Lưu lượng request/phút đã quan sát |
| `error_rate` | float 0–1 | Tỷ lệ lỗi, 0.02 = 2% |
| `latency_ms` | float 1–30000 | Độ trễ trung bình ms |
| `previous_tickets` | int 0–10000 | Số yêu cầu hỗ trợ của giờ vừa hoàn tất |
| `next_hour_tickets` | int 0–10000 | Target: số yêu cầu giờ tiếp theo |
| `incident` | tùy chọn: 0, 1 hoặc trống | Nhãn đối chiếu sự cố tại dòng quan sát |

Ví dụ header bắt buộc; có thể thêm `incident`:

```csv
observed_at,hour,day_of_week,active_users,requests_per_minute,error_rate,latency_ms,previous_tickets,next_hour_tickets,incident
2026-09-01T00:00:00+07:00,0,1,2433,431.042,0.0178,113.09,90,110,0
```

Một dòng chỉ minh họa schema, chưa đủ để train. Nhập 120–1000 dòng, tối đa 2 MiB, CSV phân cách dấu phẩy, UTF-8, chấp nhận BOM. Cấm header thừa/trùng, dòng thiếu/thừa cột, ô bắt buộc trống, NaN/Infinity, số ngoài miền và NUL. Số nguyên CSV phải là chữ số ASCII không âm. Số thập phân dùng dấu chấm; giá trị chứa dấu phẩy phải được quote theo CSV nhưng không biến thành số thập phân dấu phẩy.

Thời gian phải đúng thứ tự, liên tiếp cách một giờ, không trùng hoặc có khoảng trống. `hour`/`day_of_week` phải khớp offset ghi trong từng timestamp; backend lưu thời gian UTC. Chọn một timezone nghiệp vụ nhất quán khi chuẩn bị nguồn; parser không áp đặt mọi dòng phải có cùng offset. UI trình bày theo timezone trình duyệt.

Từ dòng thứ hai, `previous_tickets` phải bằng target dòng trước. Dòng đầu không có dòng trước trong file để đối chiếu. Không tự sort, nội suy hoặc bỏ ô sai: API từ chối nguồn và trả lỗi để bạn sửa.

## Hai tình huống

**support-load.csv:** tải có chu kỳ theo ngày/giờ, nhiễu, một số đợt tăng tải hợp lệ và sự cố mô phỏng. Target được sinh bằng một quan hệ có kiểm soát từ đặc trưng, không phải nhãn do người dùng thật xác nhận.

**shifted-load.csv:** train và validation giữ như mẫu đầu. Từ vùng test, cơ chế sinh target được cộng thêm 90; `previous_tickets` các giờ sau cũng mang giá trị mới. Một số đầu vào và quan hệ đầu vào–target thay đổi. Model chưa học chế độ mới nên lỗi test tăng mạnh.

Bốn chỉ số vận hành mà Isolation Forest dùng vẫn giống nhau giữa hai file. Vì vậy cảnh báo giống nhau dù model dự đoán thất bại. Đây là bài học về giới hạn đầu vào của detector, không phải một bộ phát hiện mọi loại drift.

## Cách dữ liệu được dùng

RF/baseline dùng bảy feature để đoán target. Isolation Forest dùng bốn feature vận hành, không dùng lịch, `previous_tickets`, target hoặc incident. Nhãn incident chỉ tính confusion matrix, không chọn model/ngưỡng.

Đánh giá là **one-step ahead**: tại mỗi giờ được kiểm, đầu vào có số yêu cầu thực tế của giờ vừa hoàn tất. Không lấy dự đoán của model quay lại làm `previous_tickets`. Không gọi kết quả này là dự báo tự chạy liên tục 24 giờ.

Hash tính trên JSON chuẩn hóa của các dòng đã parse. Tên hiển thị, BOM và cách viết số tương đương không tạo nguồn mới; thay giá trị hoặc nhãn tạo hash khác. Các bản ghi và hash giữ lại để truy nguyên từng run. Không sửa nguồn của run ready tại chỗ.
