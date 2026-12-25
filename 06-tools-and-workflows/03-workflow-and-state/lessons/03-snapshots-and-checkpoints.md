# Bài 03.03 — Snapshot đầu vào và checkpoint giữa bước

## 1. Snapshot đầu vào: Đóng băng dữ liệu ngay lúc `start`

Hãy tưởng tượng một thảm họa kiểm toán rất hay xảy ra:
- 09:00: Bạn bắt đầu chạy báo cáo từ `sales.csv` (tổng `91.45 USD`) và tạo bản nháp.
- 09:05: Ai đó lỡ ghi đè thêm 2 dòng mới vào `sales.csv` (tổng nhảy lên `140.00 USD`).
- 09:10: Nếu workflow đọc lại file `sales.csv` gốc ở bước tiếp theo → bước 1 và bước 2 tính trên **hai tập dữ liệu khác nhau**, tổng chi tiết không khớp tổng cuối!

**Giải pháp chuẩn — Input Snapshot:** Ngay tại thời điểm `start`, hệ thống sao chép (hoặc lưu bản chụp bất biến kèm `snapshot_hash`) của dữ liệu CSV vào riêng run đó. Mọi bước tiếp theo của run **chỉ đọc đúng snapshot đã khóa** — nên **nếu file CSV gốc bên ngoài thay đổi sau khi `start`, run đang chạy KHÔNG dùng dữ liệu mới!** (Muốn chạy trên dữ liệu mới phải khởi tạo một run mới riêng biệt).

## 2. Checkpoint và ranh giới `COMMIT` khi xảy ra Crash

```mermaid
flowchart LR
    S["Bước tính toán xong trong RAM"] --> W["Ghi SQLite (INSERT / UPDATE)<br/>(CHƯA commit!)"]
    W -->|"CRASH trước commit!"| RB["SQLite tự ROLLBACK<br/>Output bước đó CHƯA được lưu bền!"]
    W -->|"COMMIT thành công"| OK["Checkpoint đã lưu bền trên đĩa<br/>(Mở lại app → tiếp tục từ đây)"]
```

**Hiểu đúng về độ bền (Durability):**
- Nếu tiến trình bị tắt đột ngột (**crash**) **trước khi lệnh `commit()` hoàn tất**, toàn bộ thay đổi dở dang trong transaction đó bị hủy bỏ (rollback) — nghĩa là **output bước đó CHƯA được lưu bền!**
- Khi mở lại chương trình, run vẫn nằm sạch sẽ ở checkpoint đã commit liền trước (không bị lỗi nửa vời) và chạy lại bước đó từ đầu.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau với SQLite thật trong bộ nhớ để chứng kiến: (1) đổi nguồn gốc không ảnh hưởng snapshot đã chụp, và (2) đóng kết nối trước `commit` làm dữ liệu chưa hề được lưu bền:

```python
import hashlib
import sqlite3

# 1. Input Snapshot bất biến ngay khi start
source_csv = "North,24.00\nCentral,41.95\nSouth,25.50"
run_snapshot = str(source_csv)
snap_hash = hashlib.sha256(run_snapshot.encode()).hexdigest()[:12]

source_csv = source_csv + "\nWest,50.00"  # file nguồn đổi sau khi start!
print("Snapshot của run có bị đổi theo file nguồn không?", "West" in run_snapshot, "| hash:", snap_hash)

# 2. Mô phỏng crash trước commit trong SQLite
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE checkpoints (run_id TEXT PRIMARY KEY, step TEXT)")
conn.execute("INSERT INTO checkpoints VALUES ('run-1', 'created')")
conn.commit()

# Bắt đầu cập nhật bước 'validated' nhưng crash (rollback) TRƯỚC commit!
conn.execute("UPDATE checkpoints SET step = 'validated' WHERE run_id = 'run-1'")
conn.rollback()  # tương đương crash trước commit

saved_step = conn.execute("SELECT step FROM checkpoints WHERE run_id = 'run-1'").fetchone()[0]
print("Trạng thái còn lưu bền trong DB sau crash trước commit:", saved_step)
conn.close()
```

## 4. Tự kiểm tra

**03.03A.** Nguồn CSV đổi sau start thì run có dùng dữ liệu mới không?

**03.03B.** Crash trước commit có nghĩa output bước đó đã được lưu bền không?

---

**Đáp án ngắn:**

- **03.03A:** **Không.** Run đã chụp lại input snapshot bất biến ngay lúc `start` nên các bước tiếp theo luôn xử lý trên đúng snapshot cũ đó để đảm bảo nhất quán kiểm toán.
- **03.03B:** **Không.** Thay đổi chỉ được lưu bền sau khi transaction `commit()` hoàn tất; crash trước commit sẽ làm dữ liệu chưa được ghi nhận (bị rollback về checkpoint đã commit trước đó).

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/02-state-versus-messages.md) · [Bài tiếp](../../03-workflow-and-state/lessons/04-review-the-exact-draft.md)
