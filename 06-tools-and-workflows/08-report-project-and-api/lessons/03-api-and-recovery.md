# Bài 08.03 — API, state và phục hồi

## Endpoint theo nghiệp vụ

POST /runs tạo/tìm lại theo key; GET run/events đọc state/trace. Advance một bước, review draft, resume blocked, cancel kết thúc run đang mở. Publication route đọc bản local đã công bố.

expected_version chặn stale/concurrent writes. Input sai422, không có404, conflict409. Tool fail sau advance hợp lệ trả state failed/blocked; không suy từ200 là thành công nghiệp vụ.

## Giới hạn local

Port8004 chỉ mở khi chạy uvicorn; test client không mở server. API chưa auth/phân vai, không dùng như dịch vụ review production công khai. Chặng triển khai sẽ bàn phần vận hành.

SQLite giữ state qua restart khi DB còn và workflow_version phù hợp. Bước CPU ngắn đang giữ writer lock; task dài/nhiều worker cần queue/lease/effect policy khác.

## Thử có chủ đích

Gửi duplicate start, version cũ, review sai hash và resume khi không blocked. Đọc cả response và events để giải thích engine bảo vệ điều kiện nào.

## HTTP thành công chưa đồng nghĩa nghiệp vụ hoàn tất

Request advance đúng schema có thể chạy được handler nhưng dữ liệu sai; response HTTP 200 vẫn có status=failed và error. HTTP 422 là input API không đúng; 409 là version/state/hash/key xung đột. Client cần đọc cả mã HTTP lẫn status của run.

Trong Swagger, start và copy run_id; sau mỗi advance đọc lại version. Duyệt chỉ sau khi xem draft, truyền đúng hash/version. Hướng dẫn request và mẫu JSON nằm trong [project README](../../project/README.md#6-api-với-cùng-engine), không cần đoán payload từ tên endpoint.

## Tự làm

**08.03A.** 409 stale version có nên bỏ qua để ép advance không?

**08.03B.** API local đã có reviewer auth production chưa?

[Lời giải theo mã 08.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng endpoint/version đúng và nêu giới hạn phục vụ.

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/02-cli-review-and-publication.md) · [Bài tiếp](../../08-report-project-and-api/lessons/04-completion-and-deployment-bridge.md)
