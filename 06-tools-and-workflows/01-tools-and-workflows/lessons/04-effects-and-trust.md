# Bài 01.04 — Tool đọc, tạo nháp và có tác dụng ghi

## 1. Phân loại 3 cấp độ rủi ro của Tool (Effect Taxonomy)

Không phải mọi tool đều giống nhau! Trước khi cho phép bất kỳ vòng lặp tự động hay retry nào chạm vào tool, kỹ sư AI phải phân nó vào đúng 1 trong 3 nhóm rủi ro:

| Cấp độ Tool | Ví dụ | Chạy lại (Retry) có an toàn không? | Quyền mặc định cho Agent |
| --- | --- | --- | --- |
| **1. Read-only / Thuần túy** | Cộng tổng, đọc snapshot, tra chính sách | **Rất an toàn** (chạy 10 lần không đổi thế giới bên ngoài) | Cho phép trong allowlist |
| **2. Draft / Ghi nháp cục bộ** | Tạo bản nháp báo cáo, tạo phiếu chờ duyệt | An toàn nếu gắn **idempotency key** & phiên bản | Cho phép tạo nháp, không tự kích hoạt tác dụng cuối |
| **3. Side-effect / Công bố & Ghi ngoài** | **Gửi email**, hoàn tiền, xóa dữ liệu, **`publish_report`** | **NGUY HIỂM!** Không thể retry ngây thơ như phép cộng thuần — dễ gửi trùng 3 email hoặc trừ tiền 2 lần! | **KHÔNG cấp trực tiếp cho Agent demo** — phải qua duyệt (review) và transaction/idempotency |

## 2. Tại sao Tool gửi email KHÔNG thể retry giống phép cộng thuần?

Với phép cộng `2 + 3`, dù bị gián đoạn giữa chừng và gọi lại 5 lần, kết quả vẫn chỉ là `5` và không gây tác dụng phụ.

Với **tool gửi email**: giả sử server của bạn gửi yêu cầu tới dịch vụ email, email **đã được gửi tới hộp thư khách hàng thành công**, nhưng đúng lúc trả về phản hồi thì rớt mạng (timeout). Nếu bạn tự động retry giống phép cộng thuần → khách hàng sẽ nhận **2 hoặc 3 email giống hệt nhau** (và email đã gửi thì không thể `rollback`!).

Và trong **Agent demo của Chặng 6 (`report_flow.agent_demo`)**: Agent **KHÔNG có quyền `publish` báo cáo!** Nó chỉ được đọc, tính toán và tạo nháp — việc công bố (`publish`) luôn nằm sau chốt chặn duyệt của con người.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây gắn nhãn cấp độ tác dụng (`effect_level`) cho từng tool và tự động quyết định chính sách retry & quyền agent:

```python
TOOLS = [
    {"name": "aggregate_sales", "effect": "read_only", "agent_allowed": True, "auto_retry_safe": True},
    {"name": "create_draft", "effect": "local_draft", "agent_allowed": True, "auto_retry_safe": False},
    {"name": "publish_report", "effect": "publish_commit", "agent_allowed": False, "auto_retry_safe": False},
    {"name": "send_email", "effect": "external_side_effect", "agent_allowed": False, "auto_retry_safe": False},
]

for t in TOOLS:
    print(
        f"{t['name']:16s} | cấp={t['effect']:20s} | agent được gọi={str(t['agent_allowed']):5s} | retry thuần={t['auto_retry_safe']}"
    )
```

## 4. Tự kiểm tra

**01.04A.** Tool gửi email có thể retry giống phép cộng thuần mà không nghĩ thêm không?

**01.04B.** Agent demo của chặng có quyền publish báo cáo không?

---

**Đáp án ngắn:**

- **01.04A:** **Không.** Gửi email là tác dụng phụ bên ngoài không thể hoàn tác; retry mù quáng khi timeout có nguy cơ gửi trùng nhiều email nếu không có cơ chế chống trùng/đối soát ở phía nhận.
- **01.04B:** **Không.** Agent demo chỉ có quyền đọc dữ liệu, tính toán và tạo nháp; quyền công bố (`publish`) được giữ tách biệt sau bước review có kiểm soát.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/03-workflow-versus-agent.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/01-input-schemas.md)
