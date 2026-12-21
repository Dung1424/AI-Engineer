# Cấu hình AI cho Mây Notes

Repo chỉ dùng **Cloudflare Workers AI**; không còn model chạy trên máy (đã gỡ Whisper local và Ollama). Việc chép lời và phân tích cuộc gọi cần mạng và token Cloudflare.

| Bước | Model | Vai trò |
| --- | --- | --- |
| Chép lời | `@cf/openai/whisper-large-v3-turbo` | Audio 16 kHz mono → các đoạn có mốc thời gian |
| Phân tích | `@cf/meta/llama-3.1-8b-instruct-fast` | Tóm tắt, việc cần làm, QA Scorecard 5 tiêu chí, cảm xúc 3 chặng, vai trò người nói |

## Thiết lập

1. Tạo API token Cloudflare có quyền **Workers AI** và lấy Account ID.
2. Sao chép `backend/.env.example` thành `backend/.env`, điền hai giá trị:

```bash
CALL_CLOUDFLARE_ACCOUNT_ID=...
CALL_CLOUDFLARE_API_TOKEN=...
```

3. Chạy `python3 scripts/dev.py`. Nếu thiếu token, ứng dụng vẫn lưu được âm thanh nhưng không tự chép lời; giao diện báo "Chưa bật Cloudflare AI".

Không bao giờ commit `.env`. Token chỉ nằm trong bộ nhớ tiến trình, không ghi vào file tạm hay log.

## Biến môi trường

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `CALL_CLOUDFLARE_ACCOUNT_ID` | rỗng | Account ID Cloudflare |
| `CALL_CLOUDFLARE_API_TOKEN` | rỗng | Token Workers AI (bí mật) |
| `CALL_CLOUDFLARE_ASR_MODEL` | `@cf/openai/whisper-large-v3-turbo` | Model chép lời |
| `CALL_CLOUDFLARE_LLM_MODEL` | `@cf/meta/llama-3.1-8b-instruct-fast` | Model phân tích |
| `CALL_CLOUDFLARE_TIMEOUT_SECONDS` | `60` | Timeout mỗi lời gọi, 5–180 |
| `CALL_AUTO_PROCESS_UPLOADS` | `true` | Upload xong tự chép lời và phân tích |

`scripts/dev.py` tự cấu hình allowed origins theo cổng được chọn.

## Lỗi thường gặp

| Dấu hiệu | Cách kiểm tra |
| --- | --- |
| Badge "Chưa bật Cloudflare AI" | Kiểm tra hai biến `CALL_CLOUDFLARE_*` trong `backend/.env` rồi restart server |
| Phân tích báo JSON chưa hợp lệ | LLM thỉnh thoảng trả JSON dở; hệ thống đã tự thử lại một lần, bấm **Phân tích lại** |
| Cloudflare trả mã 429/5xx | Bị giới hạn lượt gọi hoặc lỗi tạm thời; chờ rồi bấm **Chép lại & phân tích** |
| Cuối bản chép có câu "subscribe kênh…" | Whisper tự bịa ở đoạn im lặng; hệ thống đã tự lọc các mẫu câu phổ biến |
| Model trả sai schema/nguồn | Output không được lưu; không tắt validator để "chạy cho được" |
