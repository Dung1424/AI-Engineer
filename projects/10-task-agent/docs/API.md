# API thực hành

Prefix `/api`, [Swagger](http://127.0.0.1:8019/api/docs). Giữ cookie `task_agent_session` giữa các request; curl dùng cookie jar, frontend dùng cùng origin qua Vite. Cookie là phiên ẩn danh, không phải tài khoản.

| Method | Path sau `/api` | Chức năng |
| --- | --- | --- |
| GET | `/health/ready` | API và DB nghiệp vụ sẵn sàng |
| GET | `/workspace` | Tạo nguồn lần đầu; ticket, nhóm, quy định, lịch sử |
| GET | `/provider` | Cấu hình và kiểm Ollama tags nếu có tên model |
| POST | `/runs` | Tạo hoặc replay run, trả 202 |
| GET | `/runs/{id}` | Trạng thái, đề xuất/hash, events, quyết định, receipt |
| POST | `/runs/{id}/decision` | Duyệt/từ chối đúng hash, trả 202 |
| POST | `/runs/{id}/retry` | Tiếp tục failed/interrupted, trả 202 |
| GET | `/runs/{id}/export` | Xuất JSON đầy đủ trong phiên |

## Tạo run

```json
{
  "request_id": "11111111111111111111111111111111",
  "ticket_id": "TK-1001",
  "goal": "Đọc ticket và đề xuất phân công phù hợp để tôi duyệt.",
  "mode": "demo"
}
```

Mode demo/ollama, goal 15–1200 ký tự. Request ID là UUID hex 32 ký tự viết thường: key mới cho thao tác mới, nguyên key/payload khi mất ACK. Cùng key khác payload trả 409. Client không gửi owner hoặc thread ID.

Phản hồi gồm run_id/duplicate. Sau ACK đọc GET trạng thái, không tạo run khác vì chưa thấy kết quả ngay.

## Quyết định

Đợi awaiting_review, đọc proposal rồi gửi:

```json
{
  "request_id": "22222222222222222222222222222222",
  "proposal_hash": "HASH_64_KY_TU_TU_PHAN_HOI_RUN",
  "decision": "approve"
}
```

Thay placeholder bằng hash thật, decision approve/reject. Không cho sửa nhóm/note hoặc thêm approved=true. Một quyết định cho mỗi run; cùng key/payload replay được. Key khác sau khi rời chờ duyệt trả 409.

ACK quyết định chưa có nghĩa ghi thành công: revision/capacity còn được kiểm ở lúc commit. Xem trạng thái cuối và receipt.

Retry không có key như start/decision: chỉ chuyển failed/interrupted sang queued trong transaction. Nếu mất phản hồi, đọc GET trước; đã queued/running/terminal thì không retry mù. Không đổi mục tiêu/provider. Blocked vì nguồn cũ cần run mới, không duyệt lại đề xuất cũ.

## Trạng thái và lỗi

| Trạng thái | Ý nghĩa |
| --- | --- |
| queued/running | Đang thực hiện |
| awaiting_review | Checkpoint đã dừng, chưa ghi |
| completed | Hoàn tất với receipt |
| rejected | Người dùng từ chối |
| stopped | Không thể làm hoặc ngoài phạm vi |
| limited | Hết tám lượt chọn tool |
| blocked | Vi phạm hợp đồng, nguồn cũ hoặc nhóm hết chỗ |
| failed | Lỗi provider/hệ thống, có thể tiếp tục |
| interrupted | Server dừng khi job còn hoạt động |

Trong ca lỗi sau commit trước checkpoint, receipt có thể đã tồn tại dù status failed. Tiếp tục sẽ đồng bộ graph và trả receipt trước, không ghi lần nữa. Không suy ra hiệu ứng chưa xảy ra chỉ từ status failed.

422: DTO sai. 404: run không tồn tại/ngoài phiên. 409: key/hash/status xung đột, quota hoặc thiếu cấu hình model. Ollama lỗi làm run failed, không dùng mẫu giả. Body JSON giới hạn 256 KiB; cấm trường thừa, giới hạn host/origin loopback.

Tối đa 20 run/phiên, 8 queued/running toàn app. Chưa có API xóa/reset hoặc sửa checkpoint; quản lý vòng đời dữ liệu dùng lâu dài nằm ngoài bản học này.
