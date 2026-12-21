# Bộ 6 file ghi âm mẫu kiểm thử Mây Notes (Repo 07)

Tất cả các file `.wav` trong thư mục này đều là âm thanh tiếng Việt 16 kHz mono tổng hợp để bạn tự tải lên **http://127.0.0.1:5181/** (bấm **Tải file / Ghi âm Micro**), chạy **Cloudflare Whisper v3** rồi bấm **Phân tích & Chấm điểm** để kiểm chứng khả năng chấm điểm QA, bắt cảm xúc 3 chặng, trích việc cần làm và che PII.

| # | File audio | Kịch bản | Mục tiêu kiểm thử |
| --- | --- | --- | --- |
| 1 | `01-khach-doi-tra-nhan-vien-xuat-sac.wav` | Khách đổi size áo gấp đi công tác; NV Mai chào lễ phép, tạo lệnh đổi hỏa tốc miễn phí trước 15h ngày mai | QA cao (`85–100`), cảm xúc `neutral → positive`, che SĐT `0988112233` |
| 2 | `02-khach-buc-xuc-nhan-vien-xu-ly-kem.wav` | Khách bị trừ tiền 2 lần; NV cộc lốc, đổ lỗi ngân hàng, không xin lỗi, cúp máy lạnh nhạt | **QA thấp (`< 70`)** lọt bộ lọc **QA < 70**, Coaching chỉ rõ lỗi thái độ, rủi ro **Cao** |
| 3 | `03-khach-doa-huy-goi-nhan-vien-ha-hoa.wav` | Khách mạng chập chờn 3 tối đòi hủy hợp đồng; NV Tuấn xin lỗi, hẹn kỹ thuật 9h sáng mai + giảm 50% cước | Diễn biến cảm xúc 3 chặng hạ hỏa rõ rệt **`frustrated/negative → neutral → positive`**, che SĐT `0905667788` |
| 4 | `04-khach-hoi-nhanh-hoa-don-vat-trung-tinh.wav` | Kế toán hỏi xuất lại hóa đơn VAT tháng 11, đọc Email & CCCD 12 số | Cảm xúc `neutral`, rủi ro `low`, kiểm thử **Che PII** mạnh (Email + CCCD `079092001234`) |
| 5 | `05-khach-khieu-nai-bao-hanh-leo-thang-cao.wav` | Máy lọc không khí hỏng bị từ chối bảo hành, khách dọa đăng mạng & báo hội bảo vệ NTD; NV hẹn trưởng bộ phận gọi trước 11h trưa mai | **Rủi ro leo thang Cao** (lọt bộ lọc **Rủi ro cao**), cảm xúc căng thẳng cuối cuộc gọi |
| 6 | `06-tu-van-nang-cap-goi-khach-hai-long.wav` | Khách cũ hài lòng muốn nâng cấp gói doanh nghiệp 10 người; NV tư vấn ưu đãi 2 tháng & hẹn gửi báo giá trước 16h | Cảm xúc `positive`, trích đầy đủ **Điểm đã thống nhất** & **Việc cần làm** có hạn rõ |
