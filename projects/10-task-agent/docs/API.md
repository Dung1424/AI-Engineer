# API thực hành

Prefix `/api`, [Swagger](http://127.0.0.1:8019/api/docs). Toàn bộ API mở thẳng vào không gian làm việc cục bộ `local-workspace` (không cần đăng nhập hay cookie phiên).

| Method | Path sau `/api` | Chức năng |
| --- | --- | --- |
| GET | `/health/ready` | Kiểm tra API & SQLite sẵn sàng (`scope: local_workspace`) |
| GET | `/workspace` | Danh sách ticket (kèm `security_flags`), kho đơn hàng `orders`, tải 3 đội, sổ tay 4 quy định và lịch sử runs |
| POST | `/workspace/reset` | Đặt lại về 4 ticket & 4 đơn hàng mẫu ban đầu và xóa lịch sử chạy thử (chặn `409` nếu có run đang chạy) |
| POST | `/tickets` | Tạo ticket tự do (`title`, `description`, tùy chọn `order_id`), sinh mã `TK-1005+` (`category`/`severity` mặc định `auto`) |
| GET | `/provider` | Trạng thái Cloudflare Workers AI (`available`, `model`, `engine: ticket-graph-v3`, `tools_count: 8`) |
| POST | `/runs` | Khởi chạy hoặc replay tác vụ Agent (`mode`: `cloudflare` \| `demo`), trả `202` |
| GET | `/runs/{id}` | Trạng thái, gói hành động/hash, đơn hàng đối chiếu, SLA, cảnh báo bảo mật, nhật ký tool và biên nhận |
| POST | `/runs/{id}/decision` | Phê duyệt (có thể kèm `edited_reply` và `edited_note`) hoặc từ chối đúng `proposal_hash`, trả `202` |
| POST | `/runs/{id}/retry` | Tiếp tục từ LangGraph checkpoint khi run bị `failed` hoặc `interrupted`, trả `202` |
| GET | `/runs/{id}/export?format=json` | Xuất toàn bộ dữ liệu kiểm toán JSON |
| GET | `/runs/{id}/export?format=markdown` | Xuất biên bản tác vụ & biên nhận dạng Markdown (`.md`) |

## Ví dụ gọi nhanh

```bash
# 1. Tạo ticket tự do (khách tự nhắn kèm mã đơn hàng)
curl -X POST http://127.0.0.1:8019/api/tickets \
  -H 'Content-Type: application/json' \
  -d '{"title":"Khách báo đơn ORD-903 bị rách hộp","order_id":"ORD-903","description":"Mình vừa nhận đơn ORD-903 nhưng hộp rách nát và dây bị gãy, nhờ hỗ trợ hoàn tiền gấp."}'

# 2. Chạy Agent bằng Cloudflare AI thật
curl -X POST http://127.0.0.1:8019/api/runs \
  -H 'Content-Type: application/json' \
  -d '{"request_id":"11111111111111111111111111111111","ticket_id":"TK-1001","goal":"Tra đơn hàng liên quan, đối chiếu quy định hoàn tiền & SLA, đề xuất gói xử lý và soạn phản hồi cho khách.","mode":"cloudflare"}'

# 3. Phê duyệt kèm chỉnh sửa tin nhắn khách + ghi chú nội bộ
curl -X POST http://127.0.0.1:8019/api/runs/run_id/decision \
  -H 'Content-Type: application/json' \
  -d '{"request_id":"22222222222222222222222222222222","proposal_hash":"HASH_64_KY_TU","decision":"approve","edited_reply":"Chào Minh Anh, Mây đã duyệt hoàn lại 1.200.000đ cho đơn ORD-901 về thẻ của bạn trong hôm nay.","edited_note":"Đã đối soát sao kê trừ 2 lần và duyệt hoàn đủ 1.200.000đ."}'

# 4. Tải biên bản Markdown
curl "http://127.0.0.1:8019/api/runs/run_id/export?format=markdown"
```
