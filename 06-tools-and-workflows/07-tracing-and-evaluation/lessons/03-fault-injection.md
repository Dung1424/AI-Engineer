# Bài 07.03 — Chủ động gây lỗi để kiểm phục hồi

## 1. Fault Injection: Đừng chờ lên Production mới biết code phục hồi có chạy không!

Rất nhiều hệ thống viết nhánh `except TimeoutError:` hay `rollback` nhưng **chưa từng một lần nào chạy thử các nhánh đó!** Đến khi gặp sự cố thật trên production, chính đoạn code phục hồi lại bị bug và làm hỏng dữ liệu.

**Fault Injection (Chủ động tiêm lỗi trong test)** cố ý kích hoạt các sự cố khó gặp một cách kiểm soát được:
- Tiêm lỗi tạm thời (`503`) ở lần gọi 1 để kiểm tra retry + chuyển `blocked` + `resume`.
- Tiêm đồng hồ giả (**Fake Clock**) để kiểm tra hết hạn `deadline`.
- Tiêm **crash ngay sau `INSERT` và trước `COMMIT`** để kiểm tra tính nguyên tử của transaction!

## 2. Hai kỹ thuật viết Fault Injection Test chuyên nghiệp

### a) Kiểm tra Deadline 60 giây trong 1 mili-giây bằng Fake Clock!

Bạn **KHÔNG BAO GIỜ cần `time.sleep(60)`** trong unit test chỉ để kiểm tra một `deadline = 60` giây!
- Thay vì gọi cứng `time.monotonic()` bên trong logic, hãy **tiêm hàm `clock`** (mặc định `time.monotonic`).
- Trong unit test, truyền vào một `FakeClock` trả ra `[0.0, 61.0]` → bài test kiểm tra chính xác logic vượt deadline 60 giây trong **chưa tới 0.001 giây**, nhanh và không bao giờ flaky!

### b) Tiêm "Crash sau `INSERT`, trước `COMMIT`" kiểm tra cái gì?

Bài test này kiểm tra **tính nguyên tử (Atomicity) và không để lại trạng thái nửa vời (no partial commit)**:
1. Xác nhận SQLite tự **rollback** hoàn toàn — bản ghi `publication` vừa `INSERT` **không tồn tại** sau khi mở lại kết nối, và `runs.status` vẫn sạch sẽ ở trạng thái `awaiting_review`.
2. Xác nhận hệ thống có thể **chạy lại an toàn** thao tác duyệt sau khi khởi động lại mà không dính lỗi trùng khóa hay dữ liệu rác!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thực hành **Fake Clock** (kiểm deadline 60 giây tức thì, 0 giây chờ!) và kiểm chứng crash trước commit:

```python
class FakeClock:
    def __init__(self, ticks: list[float]):
        self._ticks = iter(ticks)

    def __call__(self) -> float:
        return next(self._ticks)


def is_expired(start_ts: float, deadline_s: float, clock) -> bool:
    return (clock() - start_ts) >= deadline_s


# Kiểm tra deadline 60s tức thì không cần sleep(60)!
fake_clock = FakeClock([100.0, 161.5])
start = fake_clock()
expired = is_expired(start, deadline_s=60.0, clock=fake_clock)
print(f"Kiểm tra deadline 60s bằng FakeClock (0ms sleep): expired = {expired}")
```

## 4. Tự kiểm tra

**07.03A.** Có cần sleep60 giây để kiểm deadline trong unit test không?

**07.03B.** Crash sau insert trước commit kiểm gì?

---

**Đáp án ngắn:**

- **07.03A:** **Không.** Nên tiêm đồng hồ giả (*Fake Clock / dependency injection*) để kiểm tra logic vượt deadline 60 giây ngay tức thì trong vài mili-giây mà không làm chậm hay flaky bộ test.
- **07.03B:** Kiểm tra **tính nguyên tử (atomicity) và khả năng rollback sạch** của transaction: đảm bảo bản ghi dở dang không bị lưu nửa vời xuống DB và hệ thống vẫn giữ trạng thái nhất quán có thể chạy lại an toàn sau khi phục hồi.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/02-golden-data-and-reconciliation.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/04-evaluate-an-agent.md)
