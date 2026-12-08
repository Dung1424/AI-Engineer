# Bài 08.02 — Chạy index, hỏi CLI và gọi API

## Chạy theo thứ tự

Từ thư mục chặng sau setup: `library-rag-index`, rồi `library-rag-ask "Phí thẻ thành viên mỗi năm bao nhiêu?"`. Chỉ mục mặc định ở outputs/library-capstone/index.json. CLI in mode, backend, answer, citations, fingerprint và latency.

API chạy bằng `python -m uvicorn library_rag.api:app --host 127.0.0.1 --port 8003`. /search cho hits, /ask cho response, /health xác nhận index đã nạp. Health không thử connectivity provider nên ghi not_checked, không tuyên bố model thật khỏe chỉ vì index có.

## Mã lỗi cần phân biệt

Input sai 422. Không có index khi startup thì 503; tạo index sau đó cần restart. Provider lỗi/schema hỏng/citation model không hợp lệ trả 502. Thiếu căn cứ theo rule trả 200 với abstained=true. Index sai format làm startup fail để sửa.

Chỉ lệnh uvicorn mở server. Test dùng client trong tiến trình, không cần mở port. Dừng server bằng Ctrl+C khi xong.

## Áp dụng

Gửi cùng question qua CLI/offline service và API rồi so nội dung, bỏ trường latency khi đối chiếu. Không dùng status 200 như xác nhận answer đúng. Xem project README cho curl và request JSON chính xác.

## Tự làm

**08.02A.** Health index_ready có chứng minh Ollama đang hoạt động không?

**08.02B.** Thiếu evidence và provider timeout có cùng trạng thái không?

[Lời giải theo mã 08.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chạy đúng thứ tự và đọc đúng lỗi/mode của API.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/01-project-layers.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/03-connect-a-real-local-model.md)
