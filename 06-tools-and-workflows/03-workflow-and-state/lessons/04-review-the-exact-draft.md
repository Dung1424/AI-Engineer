# Bài 03.04 — Duyệt đúng nội dung, không chỉ một ID tác vụ

## 1. Lỗ hổng "Duyệt theo `run_id` trần" (*TOCTOU — Time of Check to Time of Use*)

Hãy hình dung tình huống nguy hiểm này:
1. 10:00 — Người quản lý mở `run-01`, thấy bản nháp ghi tổng `91.45 USD` và chuẩn bị bấm **Approve**.
2. 10:01 — Một tiến trình khác hoặc một lần chỉnh sửa nhầm cập nhật bản nháp của `run-01` thành tổng `910.45 USD`!
3. 10:02 — Người quản lý bấm **Approve**, trình duyệt chỉ gửi `{"run_id": "run-01", "decision": "approve"}`.
4. Kết quả: Người quản lý **vô tình duyệt nhầm một bản nháp mà họ CHƯA TỪNG NHÌN THẤY!**

**Cách khóa chặt chuẩn kỹ thuật:**
- Mỗi bản nháp ngay khi sinh ra được tính **`draft_hash = SHA-256(nội dung chuẩn hóa)`**.
- Lệnh **Approve** BẮT BUỘC phải gửi kèm **`expected_draft_hash` (và `expected_version`)** của đúng phiên bản người duyệt vừa đọc!
- Nếu `expected_draft_hash != current_draft_hash` → Server lập tức từ chối bằng **`409 Conflict`**, buộc người duyệt tải lại bản mới nhất rồi mới quyết định!

> **Thử tận mắt ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **State & Review**, tiến tới `awaiting_review`, **bỏ tích** ô *"Hash bản nháp khớp với bản người duyệt vừa xem"* rồi bấm **Approve** — hệ thống chặn ngay bằng **`409 CONFLICT`**!

## 2. Ranh giới trung thực giữa API cục bộ để học và Phân quyền Production

Trong project học cục bộ Chặng 6 (`uvicorn` chạy ở `127.0.0.1`), route `/review` cho phép bạn truyền tên `reviewer` trong JSON để tự thực hành luồng duyệt và kiểm thử hash/version mà chưa gắn đăng nhập OAuth/JWT.

**Ranh giới bắt buộc phải biết rõ:**
- **Review route local chưa có xác thực (authentication) & phân quyền (authorization) TUYỆT ĐỐI KHÔNG thể đem dùng nguyên xi như phân quyền production!**
- Ngoài production, danh tính người duyệt phải được xác thực từ **JWT / Session / SSO phía server** (không tin trường `reviewer` do client tự gõ!), kiểm tra đúng vai trò (ví dụ chỉ `finance_approver` mới được duyệt, không cho người tạo tự duyệt bài của chính mình — *Separation of Duties*).

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng cơ chế đối chiếu `draft_hash` chống duyệt nhầm bản nháp đã bị thay đổi:

```python
import hashlib


def hash_draft(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]


draft_v1 = "Báo cáo doanh số: Tổng = 91.45 USD (North 24.00, Central 41.95, South 25.50)"
hash_seen_by_reviewer = hash_draft(draft_v1)

# Giả sử bản nháp bị sửa thành v2 trước khi người duyệt bấm nút!
draft_v2 = "Báo cáo doanh số: Tổng = 910.45 USD"
current_db_hash = hash_draft(draft_v2)

if hash_seen_by_reviewer != current_db_hash:
    print("409 CONFLICT: Nội dung bản nháp đã thay đổi so với lúc người duyệt xem — CHẶN DUYỆT!")
else:
    print("200 OK: Khớp đúng hash bản nháp đã xem -> cho phép công bố.")
```

## 4. Tự kiểm tra

**03.04A.** Approval có nên gắn với hash nội dung đã xem không?

**03.04B.** Review route local chưa auth có thể đem dùng như phân quyền production không?

---

**Đáp án ngắn:**

- **03.04A:** **Có, rất nên (bắt buộc trong quy trình chặt).** Gắn approval với `draft_hash` (và version) bảo đảm người duyệt chỉ công bố đúng nội dung họ vừa xem, chặn lỗi duyệt nhầm bản đã bị thay đổi.
- **03.04B:** **Không.** Route local chưa có xác thực/phân quyền chỉ dùng để học cơ chế workflow; production bắt buộc phải xác thực danh tính người duyệt từ phía server (JWT/SSO) và kiểm tra quyền vai trò.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/03-snapshots-and-checkpoints.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/01-classify-failures.md)
