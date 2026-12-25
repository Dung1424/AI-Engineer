# Bài 03.02 — State nghiệp vụ khác lịch sử chat

## 1. Đừng nhầm Lịch sử Chat (`messages`) với Sổ cái Nghiệp vụ (`RunState`)!

Khi làm ứng dụng LLM, người mới rất hay chỉ lưu một danh sách `messages = [...]` rồi coi đó là toàn bộ trạng thái chương trình. Cách làm đó sẽ vỡ ngay khi bài toán có nhiều bước và cần kiểm toán:

| Khía cạnh | Lịch sử chat (`messages`) | Trạng thái nghiệp vụ (`RunState` trong DB) |
| --- | --- | --- |
| **Bản chất** | Nhật ký hội thoại bằng ngôn ngữ tự nhiên gửi cho LLM | **Sổ cái cấu trúc (Source of Truth):** `status`, `version`, `snapshot_hash`, `aggregate_total`, `draft_hash`, `publication_id` |
| **Độ tin cậy** | Dài dòng, có thể lẫn lời model diễn đạt nhầm hoặc text chưa xác minh | Rõ ràng, có kiểu chặt, truy vấn SQL được và đối chiếu từng xu |
| **Lưu checkpoint** | Chỉ lưu phần text/JSON tuần tự hóa được | **Chỉ lưu dữ liệu thuần JSON / cột DB** — TUYỆT ĐỐI KHÔNG lưu đối tượng sống như `sqlite3.Connection`, socket hay file handle! |

## 2. Tại sao KHÔNG lưu `SQLite connection` trong JSON checkpoint?

1. **Không thể tuần tự hóa (serialize):** Một `sqlite3.Connection` là tài nguyên hệ điều hành đang mở trong RAM (con trỏ bộ nhớ, file descriptor) — `json.dumps(conn)` sẽ báo lỗi `TypeError: Object of type Connection is not JSON serializable` ngay lập tức!
2. **Vô nghĩa khi khởi động lại tiến trình:** Mục đích của checkpoint là tắt hẳn chương trình hôm nay, ngày mai mở lại tiến trình mới vẫn tiếp tục được — một kết nối DB cũ đã chết ngay khi tiến trình cũ thoát. Checkpoint chỉ lưu **dữ liệu thuần (`run_id`, `status`, `version`, `draft_hash`, ...)**, còn kết nối DB được mở mới bởi tầng hạ tầng khi khởi động lại!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng phân tách sạch giữa `RunState` tuần tự hóa được thành JSON và đối tượng hạ tầng `sqlite3.Connection`:

```python
import json
import sqlite3

run_state = {
    "run_id": "run-2026-01",
    "status": "awaiting_review",
    "version": 3,
    "grand_total_usd": "91.45",
    "draft_hash": "sha256:9f4a21",
}

# 1. State thuần dữ liệu -> tuần tự hóa JSON gọn gàng
serialized = json.dumps(run_state, ensure_ascii=False)
print("JSON checkpoint hợp lệ:", serialized)

# 2. Thử đưa đối tượng sống (sqlite3.Connection) vào JSON -> báo lỗi ngay!
conn = sqlite3.connect(":memory:")
try:
    json.dumps({"state": run_state, "db_conn": conn})
except TypeError as exc:
    print("Không thể lưu Connection vào JSON checkpoint:", exc)
finally:
    conn.close()
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 11 (`projects/11-voice-support-agent`):** Tách rõ `transcript` (lịch sử lời thoại) khỏi **`DialogState`** (ý định hiện tại, mã đơn đã xác thực, danh sách phiếu hoàn tiền trong SQLite) — nhờ vậy bot không bị "quên mã đơn" hay ảo giác giữa cuộc gọi dài.

## 5. Tự kiểm tra

**03.02A.** Messages có tự là sổ cái nghiệp vụ chính xác không?

**03.02B.** Có nên lưu SQLite connection trực tiếp trong JSON checkpoint không?

---

**Đáp án ngắn:**

- **03.02A:** **Không.** `Messages` chỉ là nhật ký hội thoại/ngữ cảnh gửi cho model (có thể chứa lời diễn đạt sai hoặc thiếu cấu trúc); sổ cái nghiệp vụ phải là `RunState` có cấu trúc rõ ràng lưu bền trong DB.
- **03.02B:** **Không.** `SQLite connection` là tài nguyên sống gắn với tiến trình hiện tại, không tuần tự hóa được ra JSON và mất hiệu lực ngay khi tiến trình tắt; checkpoint chỉ được lưu dữ liệu thuần.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/01-graph-and-transitions.md) · [Bài tiếp](../../03-workflow-and-state/lessons/03-snapshots-and-checkpoints.md)
