# Bài 03.01 — Vẽ workflow bằng trạng thái và cạnh

## 1. Biến quy trình nghiệp vụ thành Đồ thị Trạng thái (State Machine)

Khi viết quy trình nhiều bước bằng một chuỗi `if/else` chắp vá, rất dễ xảy ra lỗi nhảy cóc (ví dụ công bố báo cáo chưa duyệt) hoặc kẹt treo vô hạn khi gặp sự cố.

Giải pháp chuẩn kỹ sư là mô hình hóa workflow thành **các Trạng thái (States)** và **các Cạnh chuyển hợp lệ (Allowed Transitions)**:

```mermaid
flowchart TD
    C["created"] --> V["validated"]
    V --> D["drafted"]
    D --> AR["awaiting_review<br/>(CHỐT CHẶN — KHÔNG ĐƯỢC ADVANCE THẲNG!)"]
    AR -->|"Review: Approve (đúng hash)"| COMP["completed (terminal)"]
    AR -->|"Review: Reject"| REJ["rejected (terminal)"]
    C & V & D -->|"Lỗi tạm thời hết retry"| BLK["blocked (có thể resume)"]
    BLK -->|"Resume sau khi khắc phục"| V
    C & V -->|"Lỗi dữ liệu / sai hợp đồng"| FAIL["failed (terminal)"]
```

> **Bấm thử trực tiếp ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **State & Review**, bấm **Advance 1 bước** cho tới trạng thái **`awaiting_review`** rồi thử bấm **Advance 1 bước** thêm lần nữa — bạn sẽ thấy hệ thống **CHẶN ngay**, buộc phải qua thao tác `Approve` hoặc `Reject` đúng hash!

## 2. Hai nguyên tắc thiết kế đồ thị trạng thái

1. **KHÔNG thể `advance` thẳng từ `awaiting_review` để bỏ qua bước review!**
   - Cạnh đi ra khỏi `awaiting_review` chỉ cho phép qua nhánh quyết định review rõ ràng (`approve` kèm đúng `draft_hash` hoặc `reject`), giúp chốt chặn con người (Human-in-the-loop) không thể bị vượt mặt bởi bất kỳ lệnh tự động nào.
2. **Tại sao bắt buộc phải có đường lỗi/dừng (`blocked`, `failed`, `rejected`, `cancelled`) ngay trên graph?**
   - Hệ thống thực tế **luôn gặp lỗi** (dữ liệu bẩn, timeout, hết ngân sách, người duyệt từ chối hoặc bấm hủy).
   - Khi định nghĩa rõ các trạng thái lỗi/dừng này trên graph, ứng dụng biết **chính xác bước nào có thể `resume` (như `blocked`)** và **bước nào là điểm dừng cuối cùng (`terminal state`: `completed`, `rejected`, `failed`, `cancelled`)** không được phép chạy tiếp.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây cài đặt bảng cạnh chuyển hợp lệ (`ALLOWED_TRANSITIONS`) và kiểm chứng chặn mọi nỗ lực nhảy cóc từ `awaiting_review`:

```python
ALLOWED_TRANSITIONS = {
    "created": {"validated", "blocked", "failed"},
    "validated": {"drafted", "blocked", "failed"},
    "drafted": {"awaiting_review", "blocked", "failed"},
    "awaiting_review": {"completed", "rejected"},  # CHỈ qua hành động review!
    "blocked": {"validated", "failed"},
    "completed": set(),
    "rejected": set(),
    "failed": set(),
}


def can_advance_auto(current: str, target: str) -> tuple[bool, str]:
    if current == "awaiting_review":
        return False, "CHẶN: Không thể advance tự động từ awaiting_review — bắt buộc qua review!"
    if target not in ALLOWED_TRANSITIONS.get(current, set()):
        return False, f"CHẶN: Không có cạnh hợp lệ {current} -> {target}."
    return True, f"HỢP LỆ: {current} -> {target}."


print(can_advance_auto("created", "validated"))
print(can_advance_auto("created", "completed"))
print(can_advance_auto("awaiting_review", "completed"))
```

## 4. Tự kiểm tra

**03.01A.** Có thể advance thẳng từ awaiting_review để bỏ qua review không?

**03.01B.** Vì sao cần đường lỗi/dừng trên graph?

---

**Đáp án ngắn:**

- **03.01A:** **Không.** Cạnh rời khỏi `awaiting_review` chỉ mở qua hành động review rõ ràng (`approve` kèm đúng hash/version hoặc `reject`), không cho `advance` tự động bỏ qua duyệt.
- **03.01B:** Vì quy trình thực tế sẽ gặp dữ liệu sai, lỗi tạm thời, hết ngân sách hoặc bị từ chối/hủy; định nghĩa rõ các đường lỗi và trạng thái dừng (`blocked`, `failed`, `rejected`) giúp hệ thống dừng an toàn, hiển thị đúng nguyên nhân và biết trạng thái nào được phép `resume`.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/04-untrusted-data-and-authority.md) · [Bài tiếp](../../03-workflow-and-state/lessons/02-state-versus-messages.md)
