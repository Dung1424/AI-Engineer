# Bài 08.03 — API, state và phục hồi

## 1. Cách ứng xử đúng của Client khi nhận **`409 Conflict (stale version)`**

Khi chạy API điều khiển workflow (`uvicorn report_flow.api:app`), mỗi thao tác thay đổi trạng thái (`advance`, `review`, `resume`) đều mang theo `expected_version`. Nếu một tiến trình khác vừa cập nhật run đó trước bạn, server sẽ trả về **`HTTP 409 Conflict (stale version)`**.

**TUYỆT ĐỐI KHÔNG bỏ qua lỗi `409` để cố ép `advance`!**
Cách xử lý đúng chuẩn khi nhận `409`:
1. **Dừng thao tác hiện tại.**
2. **Gọi `GET /runs/{run_id}` để đọc lại trạng thái, `version` và `draft_hash` mới nhất** từ server.
3. **Kiểm tra lại điều kiện nghiệp vụ** (run có đã bị người khác duyệt/từ chối rồi không? Nội dung bản nháp có đổi không?) rồi mới quyết định có gửi lại yêu cầu mới với `version` mới hay dừng hẳn!

```mermaid
flowchart LR
    REQ["Client gửi advance (version=1)"] -->|"409 Stale Version"| STOP["KHÔNG ép chạy tiếp!"]
    STOP --> GET["Gọi GET /runs/{id} đọc state & version mới nhất"]
    GET --> DEC{"Còn hợp lệ để chạy tiếp?"}
    DEC -->|"Còn & đã đọc bản mới"| RETRY["Gửi lại với version mới"]
    DEC -->|"Đã completed / rejected / đổi nội dung"| HALT["Hiển thị trạng thái mới cho người dùng"]
```

## 2. Nhắc lại ranh giới bảo mật của API cục bộ

API học tập cục bộ của Chặng 6 chạy trên `127.0.0.1` để bạn dễ dàng thử nghiệm mọi mã lỗi (`200`, `409`, `422`), kiểm tra idempotency và phục hồi sau crash. **Nó CHƯA có lớp xác thực & phân quyền người duyệt chuẩn production (`reviewer auth`)!**

Khi đưa hệ thống như thế này lên môi trường công ty thật, bắt buộc phải bổ sung:
- Xác thực người dùng bằng **OAuth2 / OIDC / JWT** ở phía server,
- Phân quyền vai trò (**RBAC** — ai được tạo run, ai được quyền duyệt, ai chỉ được xem audit trace),
- HTTPS/TLS, giới hạn tốc độ gọi (*rate limiting*) và bảo vệ khóa bí mật (*secrets management*).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa luồng xử lý chuẩn của Client khi gặp `409 stale version` (tải lại state mới nhất thay vì cố ép ghi đè):

```python
server_run = {"run_id": "r1", "status": "awaiting_review", "version": 2, "draft_hash": "h-new"}


def client_handle_advance(expected_version: int) -> str:
    if expected_version != server_run["version"]:
        # 409 Stale Version -> đọc lại state mới nhất, KHÔNG ép advance!
        latest = dict(server_run)
        return (
            f"Nhận 409 (expected={expected_version}, actual={latest['version']}). "
            f"Đọc lại state mới: status='{latest['status']}', hash='{latest['draft_hash']}' -> chờ quyết định review."
        )
    return "200 OK -> Advance thành công."


print(client_handle_advance(expected_version=1))
```

## 4. Tự kiểm tra

**08.03A.** 409 stale version có nên bỏ qua để ép advance không?

**08.03B.** API local đã có reviewer auth production chưa?

---

**Đáp án ngắn:**

- **08.03A:** **Không.** Lỗi `409 stale version` báo hiệu dữ liệu/trạng thái đã bị thay đổi bởi một thao tác khác; client phải đọc lại state và version mới nhất rồi đánh giá lại, tuyệt đối không bỏ qua để ép `advance`.
- **08.03B:** **Chưa.** API local chỉ phục vụ học và kiểm thử luồng workflow cục bộ; trước khi đưa lên production phải bổ sung xác thực danh tính người duyệt (JWT/SSO) và phân quyền RBAC phía server.

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/02-cli-review-and-publication.md) · [Bài tiếp](../../08-report-project-and-api/lessons/04-completion-and-deployment-bridge.md)
