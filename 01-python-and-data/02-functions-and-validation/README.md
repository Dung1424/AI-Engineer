# Bài 02 Hàm và kiểm tra dữ liệu

**Mục tiêu:** tách một việc thành hàm và xử lý dữ liệu sai mà không dừng cả chương trình.

> **Thử ngay ở Phòng thí nghiệm Python & Dữ liệu bên trên:** chọn tab **Kiểm tra & JSON**, quan sát cách các dòng bẩn (thiếu `region`, `qty` âm, `price = "abc"`) được tách riêng thay vì làm sập cả đường ống!

## Một bản ghi và nhiều bản ghi

`{"name": "An", "score": "8"}` là `dict`: các khóa gắn với giá trị (`record["score"]`). Một `list` chứa nhiều `dict` giống hệt mảng JSON object bạn làm việc ở backend hay API AI.

```mermaid
flowchart LR
    RAW["Giá trị thô raw<br/>(' 7.5 ', 'abc', 'nan', None, True)"] --> C1["1. Chặn None / bool / rỗng"]
    C1 --> C2["2. Ép float(raw)<br/>(sai kiểu → ValueError)"]
    C2 --> C3["3. Kiểm math.isfinite(val)<br/>(chặn NaN / inf)"]
    C3 --> C4["4. Kiểm miền [0, 10]<br/>(ngoài miền → ValueError)"]
    C4 --> OK["Trả float hợp lệ"]
```

Ba nguyên tắc vàng khi kiểm tra dữ liệu:
1. **Bắt đúng ngoại lệ cụ thể (`except ValueError:`):** không dùng `except:` trùm tất cả để che giấu lỗi lập trình khác.
2. **Chặn cả `NaN` và `inf` bằng `math.isfinite(score)`:** vì `float("nan")` và `float("inf")` **không** gây lỗi khi ép kiểu nhưng sẽ phá hỏng toàn bộ trung bình!
3. **KHÔNG âm thầm đổi điểm lỗi thành `0`:** thay điểm bị thiếu/lỗi bằng `0` sẽ kéo tụt sai lệch điểm trung bình của cả lớp — phải tách riêng sang danh sách lỗi để báo cáo minh bạch.

## Thực hành chạy thử ngay trong bài

```python
import math


def parse_score_demo(raw) -> float:
    if raw is None or isinstance(raw, bool):
        raise ValueError("Thiếu giá trị hoặc sai kiểu bool.")
    val = float(str(raw).strip())
    if not math.isfinite(val) or not (0.0 <= val <= 10.0):
        raise ValueError(f"Điểm ngoài miền [0, 10] hoặc không hữu hạn: {raw!r}")
    return val


for item in [" 7.5 ", "abc", "nan", 12, True, "8"]:
    try:
        print(f"raw={item!r:8s} -> HỢP LỆ: {parse_score_demo(item)}")
    except ValueError as exc:
        print(f"raw={item!r:8s} -> LOẠI:   {exc}")
```

## Chạy ví dụ

```bash
python 02-functions-and-validation/example.py
```

An có điểm hợp lệ `8.0`; Bình bị loại vì `abc`. Sửa dữ liệu để thêm một người có `score="nan"`, rồi quan sát nhánh báo lỗi.

## Bài tự làm

Trong `exercises.py`, viết `parse_score(raw)` trả một `float` hữu hạn thuộc `[0, 10]`. Trường hợp thiếu/rỗng, sai kiểu, không phải số hoặc ngoài miền phải báo `ValueError`. Các đầu vào bài này là chuỗi, số hoặc `None`, không dùng giá trị boolean làm điểm.

Tiếp theo viết `separate_scores(values)`: gọi lại hàm trên, gom các điểm đúng theo thứ tự, đếm các giá trị sai, không sửa danh sách đầu vào.

| Lời gọi | Kết quả |
| --- | --- |
| `parse_score(" 7.5 ")` | `7.5` |
| `parse_score("abc")`, `parse_score("nan")`, `parse_score(12)` | Báo `ValueError`. |
| `separate_scores(["8", "", "abc", "11", "6"])` | `([8.0, 6.0], 3)` |
| `separate_scores([])` | `([], 0)` |

```bash
python check_exercises.py --lesson 02
```

Bạn đạt bài khi phân biệt được trả về một giá trị hợp lệ với báo một lỗi, và giải thích vì sao không nên âm thầm đổi điểm sai thành 0. Có thể đối chiếu **đáp án** (mở tab *Thực hành & đáp án* ngay trong bài) sau khi thử.

[Bài tiếp theo CSV và JSON](../03-csv-and-json/README.md)
