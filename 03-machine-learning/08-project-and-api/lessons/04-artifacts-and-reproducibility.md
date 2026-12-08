# Bài 08.04 — Lưu pipeline, ngưỡng và phiên bản cùng nhau

## Một classifier rời chưa đủ

Nếu chỉ lưu LogisticRegression mà quên imputer/scaler/encoder, lúc phục vụ có thể tạo một không gian đặc trưng khác. Bundle của project lưu cả pipeline,threshold,features,model_version và sklearn_version.

Khi nạp, kiểm tra tên/thứ tự đặc trưng và phiên bản thư viện theo giao ước minh họa. API lấy threshold từ bundle, không viết một số mới 0.5 trong route rồi vô tình đổi hành vi đã chấm test.

## Artifact đáng tin và môi trường tương thích

joblib dựa trên cơ chế pickle, việc load có thể thực thi code. Chỉ nạp file do project/nguồn tin cậy tạo; API không nhận upload đường dẫn/model của khách để load. Đây là điều kiện vận hành cụ thể của cách lưu đã chọn.

Lưu phiên bản Python/thư viện, seed, dataset hash và cấu hình giúp đối chiếu. Seed một mình không bảo đảm mọi môi trường/phiên bản cho đúng từng bit. requirements xác định miền hoặc phiên bản chính, lock/snapshot ghi môi trường đã chạy thử.

## Chạy lại một thí nghiệm

Dùng cùng CSV, splitseed và cấu hình; ghi output sang thư mục mới. So report, manifest và dự đoán trên một số mẫu. Nếu cần đổi phiên bản thư viện, chạy lại kiểm chứng thay vì nạp artifact cũ và mặc định tương thích.

## Áp dụng và phạm vi

Trong checkout học tập, đường dẫn mặc định suy ra từ mã nguồn. Khi đóng gói/chuyển máy, truyền đường dẫn dữ liệu/output phù hợp; API có biến môi trường TICKET_ML_ARTIFACT để chỉ artifact đã chọn. Đừng phụ thuộc máy triển khai có nguyên đường dẫn Downloads của người biên soạn.

Version model là tên định danh; một chuỗi v1 không tự mô tả hết điều kiện học. Cần đi cùng báo cáo và dữ liệu/giao ước đã ghi để người khác thực sự kiểm chứng được.

## Tự làm

**08.04A.** Vì sao giữ nguyên pipeline nhưng đổi threshold từ bundle thành 0.5 vẫn có thể làm metric API khác report?

**08.04B.** Có nên cung cấp endpoint cho client gửi một file joblib bất kỳ rồi server load trực tiếp không?

[Lời giải: tìm mã 08.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đóng gói được model cùng preprocessing/ngưỡng/giao ước và hiểu điều kiện để nạp, chạy lại an toàn.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/03-reports-and-model-card.md) · [Bài tiếp](../../08-project-and-api/lessons/05-api-request-flow.md)
