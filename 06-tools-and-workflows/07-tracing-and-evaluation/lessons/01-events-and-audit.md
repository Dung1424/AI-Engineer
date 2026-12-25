# Bài 07.01 — Trace cho biết điều gì thật sự đã chạy

## 1. Nhật ký sự kiện có cấu trúc (Structured Audit Trace) là gì?

Khi một hệ thống nhiều bước chạy sai lúc 2 giờ sáng, câu trả lời không nằm trong trí nhớ của lập trình viên mà nằm trong **Audit Trace**: chuỗi sự kiện có dấu thời gian, `run_id`, `step`, `event_type`, `status`, `latency_ms` và `payload_hash` (tuyệt đối không ghi mật khẩu/API key!).

```mermaid
flowchart LR
    E1["run_started<br/>(snapshot_hash)"] --> E2["tool_requested<br/>(đã gửi đề xuất)"]
    E2 --> E3["tool_confirmed / failed<br/>(kết quả thật sau thực thi)"]
    E3 --> E4["review_approved<br/>(draft_hash + reviewer)"]
    E4 --> E5["publication_committed<br/>(cùng transaction SQLite!)"]
```

## 2. Hai quy tắc đọc Trace như một kiểm toán viên

1. **Sự kiện `requested` KHÔNG chứng minh effect đã `confirmed`!**
   - `effect_requested` chỉ chứng minh ứng dụng đã **bắt đầu gửi yêu cầu** (trước khi chạm đích hoặc trước khi nhận xác nhận).
   - Giữa `requested` và `confirmed`, thao tác vẫn có thể bị lỗi mạng, bị từ chối hoặc crash! Chỉ khi thấy sự kiện **`confirmed` / `committed`** (hoặc đối soát trực tiếp trạng thái ở hệ thống đích) mới được kết luận tác dụng đã hoàn tất.
2. **Event chưa `commit` CÓ THỂ MẤT KHI CRASH!**
   - Nếu bạn ghi `INSERT INTO audit_events ...` bên trong cùng một transaction đang mở, hoặc chỉ giữ log trong bộ đệm RAM chưa flush xuống đĩa, thì khi tiến trình crash trước lúc `commit`, **bản ghi event đó cũng sẽ bị rollback / mất theo!**
   - Trong thực tế, nếu muốn giữ lại dấu vết nỗ lực thất bại ngay cả khi bước chính rollback, ta phải ghi log thất bại ở một transaction/kênh độc lập sau khi bắt ngoại lệ.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để quan sát cách sự kiện `requested` khác hẳn `confirmed`, và cách một event chưa commit bị mất khi SQLite rollback sau crash:

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE trace_events (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, event TEXT)")

# 1. Ghi sự kiện đã commit -> còn nguyên sau sự cố
with conn:
    conn.execute("INSERT INTO trace_events (run_id, event) VALUES ('run-1', 'publish_requested')")

# 2. Ghi sự kiện chưa commit rồi crash (rollback) -> MẤT!
conn.execute("INSERT INTO trace_events (run_id, event) VALUES ('run-1', 'publish_confirmed')")
conn.rollback()

events = [row[0] for row in conn.execute("SELECT event FROM trace_events WHERE run_id='run-1'")]
print("Trace còn lại trong DB:", events)
print("Đã có publish_confirmed chưa?", "publish_confirmed" in events)
conn.close()
```

## 4. Tự kiểm tra

**07.01A.** Requested có chứng minh effect đã confirmed không?

**07.01B.** Event chưa commit có thể mất khi crash không?

---

**Đáp án ngắn:**

- **07.01A:** **Không.** `requested` chỉ ghi nhận yêu cầu đã được phát đi/bắt đầu; thao tác vẫn có thể thất bại hoặc bất định trước khi có xác nhận `confirmed`.
- **07.01B:** **Có.** Bất kỳ bản ghi event nào chưa được `commit` (hoặc chưa ghi bền ra đĩa) đều sẽ bị rollback/mất khi tiến trình crash đột ngột.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/04-frameworks-and-mcp.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/02-golden-data-and-reconciliation.md)
