# Bài 05.02 — Ledger và transaction của publication cục bộ

## 1. Tại sao `completed` và bản ghi `publication` PHẢI nằm trong CÙNG 1 Transaction?

Khi người duyệt bấm **Approve**, hệ thống cần cập nhật 2 bảng trong SQLite:
1. Bảng `publications`: ghi nhận báo cáo đã được công bố (có ràng buộc `UNIQUE(run_id)` chống công bố 2 lần!).
2. Bảng `runs`: chuyển `status` từ `awaiting_review` sang `completed`.

Hãy xem chuyện gì xảy ra nếu bạn tách 2 lệnh này thành **2 transaction riêng biệt** và server bị crash đúng ở giữa:
- **Kịch bản vỡ 1:** `publications` đã ghi xong, nhưng `runs` vẫn kẹt ở `awaiting_review` → người duyệt thấy chưa xong lại bấm duyệt lần nữa!
- **Kịch bản vỡ 2:** `runs` đã là `completed`, nhưng bảng `publications` lại rỗng không có báo cáo nào!

**Giải pháp — Atomic Transaction (Tất cả cùng thành công, hoặc tất cả cùng Rollback):**
Gộp `INSERT INTO publications` + `UPDATE runs SET status='completed'` + ghi `audit_event` vào **ĐÚNG MỘT transaction SQLite duy nhất** (`with conn:`). Hoặc cả 3 cùng được commit bền vững, hoặc nếu có lỗi/crash trước commit thì cả 3 cùng quay lui sạch sẽ!

## 2. Ranh giới của SQLite Rollback: Rollback chỉ thu hồi DB cục bộ, KHÔNG thu hồi thế giới bên ngoài!

- `conn.rollback()` chỉ hủy bỏ các dòng `INSERT/UPDATE` nằm bên trong tệp SQLite cục bộ.
- **SQLite rollback KHÔNG BAO GIỜ thu hồi được một email đã gửi ra ngoài, tin nhắn Slack đã bắn hay giao dịch chuyển tiền đã thực hiện!** Vì thế tuyệt đối không nhét lời gọi mạng có tác dụng ngoài vào giữa một transaction DB rồi tin rằng rollback sẽ "rút lại" hành động ngoài đó.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau với SQLite thật để chứng kiến ràng buộc `UNIQUE(run_id)` và tính nguyên tử của `with conn:` khi xảy ra lỗi giữa chừng:

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE runs (run_id TEXT PRIMARY KEY, status TEXT)")
conn.execute("CREATE TABLE publications (run_id TEXT PRIMARY KEY, total TEXT)")
conn.execute("INSERT INTO runs VALUES ('run-1', 'awaiting_review')")
conn.commit()

# Thử mô phỏng lỗi giữa chừng khi gộp cùng 1 transaction -> cả 2 bảng giữ nguyên sạch sẽ!
try:
    with conn:
        conn.execute("INSERT INTO publications VALUES ('run-1', '91.45')")
        raise RuntimeError("Giả lập crash trước khi cập nhật runs.status!")
        conn.execute("UPDATE runs SET status = 'completed' WHERE run_id = 'run-1'")
except RuntimeError as exc:
    print("Bắt sự cố giữa chừng:", exc)

print("Bảng runs sau rollback:        ", conn.execute("SELECT * FROM runs").fetchall())
print("Bảng publications sau rollback:", conn.execute("SELECT * FROM publications").fetchall())
conn.close()
```

## 4. Tự kiểm tra

**05.02A.** SQLite rollback có thu hồi email đã gửi không?

**05.02B.** Vì sao state completed và publication cùng transaction?

---

**Đáp án ngắn:**

- **05.02A:** **Không.** Rollback của SQLite chỉ hoàn tác các thay đổi dữ liệu trong database cục bộ, không thể thu hồi tác dụng phụ đã xảy ra bên ngoài như email đã gửi.
- **05.02B:** Để đảm bảo tính nguyên tử (atomic): không bao giờ xuất hiện trạng thái lệch nửa vời kiểu báo cáo đã có trong `publications` nhưng run vẫn `awaiting_review`, hoặc run đã `completed` mà không hề có bản ghi `publication`.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/01-request-keys.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/03-external-effects-and-outbox.md)
