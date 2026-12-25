# Bài 05.04 — Hai request cùng version: xử lý cạnh tranh

## 1. Khóa lạc quan (*Optimistic Concurrency Control*) bằng `expected_version`

Điều gì xảy ra khi **2 tab trình duyệt (hoặc 2 worker)** cùng lúc gửi lệnh `POST /runs/run-1/advance` với cùng `expected_version = 0`?

```sql
UPDATE runs
SET status = 'validated', version = version + 1
WHERE run_id = 'run-1' AND version = 0;
```

- **Request A đến trước:** thấy `version = 0` khớp → `rowcount = 1` → **THẮNG**, nâng `version` từ `0` lên **`1`**.
- **Request B đến sau (dù chỉ 1 mili-giây):** vẫn tìm `version = 0` nhưng lúc này DB đã là `1` → **`rowcount = 0`** → server lập tức trả về **`409 Conflict (stale version)`**!

Do đó, **hai request cùng `expected_version = 0` KHÔNG BAO GIỜ cùng `advance` thành công!** Chỉ đúng một request thắng, request còn lại bị chặn sạch để tránh chạy trùng bước hoặc ghi đè trạng thái mới bằng trạng thái cũ (*lost update*).

> **Thử tận mắt ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **Idempotency & Lock**, bấm **`2 Request cùng version=0`** để xem Request #1 thắng nâng version `0 → 1` còn Request #2 nhận `409 STALE VERSION`!

## 2. Tại sao KHÔNG ĐƯỢC giữ `SQLite lock` trong suốt một lời gọi LLM dài?

SQLite chỉ cho phép **1 writer tại một thời điểm** (và giữ write lock chặn mọi yêu cầu ghi khác trên toàn bộ file DB).

Nếu bạn mở `BEGIN IMMEDIATE` giữ khóa SQLite trong khi chờ gọi LLM mất **5–15 giây**:
- Mọi request khác (`/health` ghi log, người dùng khác tạo run, người duyệt bấm Approve) đều bị **đóng băng và báo lỗi `database is locked`!**
- **Mẫu đúng chuẩn:**
  1. Đọc snapshot + `version` hiện tại rồi **đóng transaction đọc ngay** (mất < 1ms).
  2. Gọi LLM / tính toán lâu **bên ngoài DB transaction** (không giữ lock!).
  3. Khi có kết quả, mở transaction ghi ngắn (< 2ms) với điều kiện **`WHERE run_id = ? AND version = ?`** (khóa lạc quan) để lưu kết quả và nâng `version + 1`!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau với SQLite thật để kiểm chứng hai cập nhật cùng `expected_version = 0`: đúng 1 cái `rowcount == 1`, cái thứ hai `rowcount == 0` (`409 Conflict`):

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE runs (run_id TEXT PRIMARY KEY, status TEXT, version INTEGER)")
conn.execute("INSERT INTO runs VALUES ('run-1', 'created', 0)")
conn.commit()


def try_advance(run_id: str, expected_version: int, next_status: str) -> tuple[int, str]:
    with conn:
        cur = conn.execute(
            "UPDATE runs SET status = ?, version = version + 1 WHERE run_id = ? AND version = ?",
            (next_status, run_id, expected_version),
        )
    if cur.rowcount == 1:
        return 200, f"THẮNG: nâng version {expected_version} -> {expected_version + 1}"
    return 409, f"STALE VERSION: expected_version={expected_version} không còn khớp DB!"


print("Request A (expected_version=0):", try_advance("run-1", 0, "validated"))
print("Request B (expected_version=0):", try_advance("run-1", 0, "validated"))
conn.close()
```

## 4. Tự kiểm tra

**05.04A.** Hai request expected_version0 có cùng được advance thành công không?

**05.04B.** Có nên giữ SQLite lock qua một LLM call dài không?

---

**Đáp án ngắn:**

- **05.04A:** **Không.** Nhờ điều kiện cập nhật nguyên tử `WHERE run_id = ? AND version = 0`, chỉ đúng 1 request cập nhật được (`rowcount = 1`) và nâng version lên 1; request còn lại có `rowcount = 0` và nhận lỗi `409 Conflict`.
- **05.04B:** **Không.** Giữ write lock SQLite trong suốt một lời gọi mạng/LLM dài nhiều giây sẽ chặn toàn bộ thao tác ghi khác và gây lỗi `database is locked`; phải thực hiện gọi LLM bên ngoài transaction rồi mới ghi nhanh bằng optimistic lock (`expected_version`).

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/03-external-effects-and-outbox.md) · [Bài tiếp](../../06-bounded-agents/lessons/01-tool-calling-loop.md)
