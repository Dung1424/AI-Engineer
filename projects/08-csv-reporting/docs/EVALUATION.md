# Đánh giá repo 08

Kiểm ngày **09/12/2026**, macOS arm64, Go 1.27.2, Node 26.0.0. Phân biệt ba loại bằng chứng: test quy tắc, đối chiếu API thật và kiểm thao tác giao diện. Chưa đánh giá suy luận LLM thật.

## Đối chiếu số liệu qua API đang chạy

`scripts/evaluate.py` mở phiên riêng, import CSV đóng kèm, gọi API Go/SQLite rồi tính độc lập bằng Python Decimal từ các ô source. Kiểm cả tổng, nhóm, dòng evidence, fact IDs và replay note. Script không dùng code analytics Go để tính giá trị kỳ vọng.

| Ca | Dòng nguồn / dùng | Kỳ vọng Decimal | Go trả | Nguồn kiểm |
| --- | --- | --- | --- | --- |
| sales: tổng amount theo category | 24 / 24 | 3730000 | 3730000 | 3 nhóm, 24 dòng evidence |
| data-quality: Website AND Sách | 8 / 2 | 0.3 | 0.3, exact 3/10 | 1 nhóm, 2 dòng evidence |

Nhận xét template tạo thành công; tất cả selected IDs thuộc facts của snapshot; gửi lại cùng request ID trả cùng note. Kết quả lưu tại [evaluation-snapshot.json](evaluation-snapshot.json); chạy lại ghi file runtime riêng.

Các giá trị đối chiếu thêm trong test/UI:

| Phạm vi | Kết quả |
| --- | --- |
| sales: category Khóa học | 2390000 từ 6 dòng |
| sales: Sách | 935000 từ 10 dòng |
| sales: Văn phòng phẩm | 405000 từ 8 dòng |
| data-quality: reject | Dừng với 1 ô thiếu, 2 ô sai số trong cột amount |
| data-quality: exclude | 5/8 dòng, tổng 150.15; số âm -25.5 được giữ |
| Trung bình của 0,0,1 | exact 1/3, display 0.333333, rounded true |
| Trung bình của 0.1,0.2,0.9 | 0.4, không lấy trung bình hai trung bình nhóm |

Đây là dữ liệu nhỏ hư cấu, không phải benchmark quy mô lớn hoặc chứng minh kết quả nghiệp vụ mọi loại CSV. Go source còn có thể có lỗi ngoài tập test; exact arithmetic chỉ giải quyết biểu diễn/tính toán trong grammar đã hỗ trợ.

## Kiểm tự động

**Go:** 21 hàm test cấp cao cùng nhiều subtest. `go test -race -count=1 ./...`, `go vet ./...` và `go mod verify` đã qua. Dùng SQLite thật cho HTTP/repository; kiểm parser, giới hạn, thập phân, nhóm, filter, row reconciliation, formula mitigation, owner scope, cascade, review revision, concurrency cùng request ID và startup interrupted.

Provider giả lập kiểm ID bịa/trùng, trường dư, output không JSON hoặc có trailing JSON, length cutoff, model thiếu/đổi digest. Worker mock chỉ dùng để chủ động tạo chậm/lỗi; không dùng kết quả đó làm chứng cứ suy luận thật.

**Frontend:** 12 test qua; kiểm snapshot không bị form sửa, lỗi giữ cấu hình, note retry cùng key, ACK/GET failure, polling dừng, response cũ không ghi đè analysis mới, review CAS giữ bản nháp, note lịch sử, escape CSV và định dạng chuỗi số lớn. TypeScript/Vue build thành công.

## Kiểm Chrome

Đã thêm mẫu sales, tính 3.730.000, mở nhóm Khóa học với 6 dòng, tạo template và lưu đối chiếu. Mẫu lỗi dừng đúng thông báo; chọn exclude cho tổng 150,15. Hai filter Website/Sách cho 0,3; mở snapshot cũ vẫn giữ 150,15 và cấu hình riêng.

Viewport 390 × 844 có document width 390; bảng evidence cuộn trong dialog, không làm toàn trang tràn ngang. Đã reset viewport sau kiểm. Không có lỗi console trong tab đã kiểm. Export và xóa cascade kiểm bằng API test, không tự xóa dữ liệu của người dùng trên giao diện.

## Phần chưa xác minh

Ollama readiness false, chưa inference model thật. Chưa đo độ phù hợp của việc chọn fact bằng LLM, latency của model, tải nhiều người dùng, file hàng triệu dòng, dữ liệu nghiệp vụ nhiều đơn vị/ngày/trùng, hoặc tấn công mọi phần mềm bảng tính. Không có câu hỏi tự do/SQL sinh tự động để đánh giá. Cần tập dữ liệu đại diện, expectation độc lập và người hiểu nghiệp vụ trước khi mở rộng thực tế.
