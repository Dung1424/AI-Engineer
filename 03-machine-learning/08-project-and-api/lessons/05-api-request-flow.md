# Bài 08.05 — API: từ JSON tới điểm số và nhãn

## Khởi động khác với xử lý từng request

Sau khi train, chạy `python -m uvicorn ticket_ml.api:app --host 127.0.0.1 --port 8001` từ môi trường đã cài project. Mở http://127.0.0.1:8001/docs để thử API. Không cần mở dịch vụ ra internet cho bài này.

Lifespan nạp bundle một lần. GET /health trả ready khi có model; nếu chưa có artifact thì trả 503 với hướng dẫn train. Việc import module không tự fit hoặc tải model qua mạng.

## Request đi qua những lớp nào

POST /predict nhận bốn tên đầu vào: message_length,previous_contacts,channel,customer_tier. Ví dụ 250,2,email,standard. Schema kiểm tra miền số, mã nhóm và từ chối trường ngoài hợp đồng. Trường thiếu được phép theo chính sách imputer, nhưng payload hoàn toàn rỗng bị từ chối.

Route chuyển request hợp lệ cho PredictionService. Service tạo DataFrame đúng cột, chuyển None thành giá trị thiếu, dùng pipeline transform/predict_proba, tìm cột classes_==1, so threshold rồi trả model_version cùng kết quả. Không có nhãn thật trong request.

## HTTP thành công chưa phải model dự đoán đúng

422 biểu thị đầu vào không đạt schema. 503 khi chưa có model sẵn sàng. 200 nghĩa đường xử lý thành công và trả đúng giao ước, chưa chứng minh nhãn dự đoán khớp thực tế. Chất lượng đó được chấm bằng nhãn thật và cách đánh giá phù hợp.

Trường `predicted_probability` là ước lượng của model chưa hiệu chuẩn trong project. Đừng đổi tên nó thành “độ chắc chắn tuyệt đối”. Nhãn cần theo dõi cũng chưa tự tạo tác vụ gọi khách; hành động vận hành nằm ngoài route minh họa này.

## Thực hành

Gửi một request đúng, một request số âm, một request có trường lạ và một request thiếu một phần thông tin. So kết quả API với gọi pipeline offline trên cùng dữ liệu. Sau nhiều request, kiểm tra artifact/tham số không đổi để xác nhận inference không train ngầm.

## Tự làm

**08.05A.** HTTP 200 và predicted label=1 có đủ chứng minh ticket thật cần follow-up không?

**08.05B.** Một request chỉ có channel=email được chấp nhận trong project. Những trường thiếu lấy thống kê từ đâu?

[Lời giải: tìm mã 08.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được request qua schema, service, pipeline và response, phân biệt lỗi HTTP với lỗi dự đoán.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/04-artifacts-and-reproducibility.md) · [Bài tiếp](../../08-project-and-api/lessons/06-completion-and-next-steps.md)
