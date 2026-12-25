# Bài 01 Python cơ bản

**Mục tiêu:** đọc được một chương trình ngắn, dùng điều kiện để ra quyết định và dùng vòng lặp để xử lý nhiều giá trị. Đây là phần ôn nhanh cho người đã từng lập trình web.

## Từ dữ liệu đến kết quả

Một biến là tên gắn với một giá trị. So sánh nhanh 4 kiểu dữ liệu cơ bản bạn dùng mỗi ngày khi làm AI:

| Kiểu Python | Ví dụ | Dùng cho việc gì? | Lưu ý hay nhầm |
| --- | --- | --- | --- |
| `str` | `"An"`, `"8"` | Tên, văn bản, dữ liệu thô đọc từ CSV | `"8"` là chuỗi, **khác** số `8`! |
| `int` | `3`, `0`, `100` | Số đếm, chỉ số lớp (`class index`) | — |
| `float` | `8.0`, `4.9` | Điểm số, xác suất, trọng số mô hình | `=` là gán, `==` là so sánh bằng |
| `bool` | `True`, `False` | Kết quả điều kiện (`score >= 5`) | Không dùng `bool` làm điểm số |

```python
scores = [8, 6, 10, 4, 7]
total = 0.0
passed = 0

for score in scores:
    total += score
    if score >= 5:
        passed += 1

print(f"Tổng={total:.1f} | Trung bình={total / len(scores):.1f} | Số người đạt={passed}")
```

Sau dấu `:` là một khối code được thụt vào đúng **4 dấu cách** (không trộn tab và dấu cách). Biến tổng/đếm (`total`, `passed`) **bắt buộc khởi tạo trước vòng lặp** — nếu đặt `passed = 0` bên trong `for`, mỗi lượt chạy sẽ xóa sạch kết quả lượt trước!

## Chạy và quan sát

Từ thư mục chặng:

```bash
python 01-python-basics/example.py
```

Kết quả có tổng `35`, trung bình `7.0`, số người đạt `4`. Hãy đổi điểm `4` thành `5`: tổng thành `36`, trung bình `7.2`, số người đạt thành `5`. Đoán trước rồi mới chạy.

## Bài tự làm

Mở `exercises.py`, thay từng `raise NotImplementedError(...)` bằng code của bạn. Phân biệt rõ:
- `print(...)` chỉ hiển thị ra màn hình (hàm trả về `None`),
- `return ...` trả kết quả về cho nơi gọi để tính toán và kiểm thử tự động tiếp.

| Hàm | Đầu vào và đầu ra mẫu |
| --- | --- |
| `discounted_price(price, percent)` | `(100000, 20)` → `80000`; `(100, 0)` → `100`; `(100, 100)` → `0`. |
| `classify_score(score)` | `5` → `"đạt"`; `4.9` → `"chưa đạt"`. |
| `count_passed(scores)` | `[8, 6, 10, 4, 7]` → `4`; `[]` → `0`. |

Bài này giả định giá không âm, phần trăm từ 0 đến 100 và điểm từ 0 đến 10. Tập trung vào phép tính/điều kiện; kiểm tra đầu vào lỗi sẽ học ở bài 02.

```bash
python check_exercises.py --lesson 01
```

## Khi nào chuyển bài

Bạn cần giải thích được vì sao biến tổng/đếm nằm trước vòng lặp, phân biệt `print` với `return`, và xử lý được danh sách rỗng (`[]` không bị lỗi chia cho `0`). Tự viết thêm một trường hợp kiểm tra cho mỗi hàm. Sau khi thử, có thể đối chiếu **đáp án** (mở tab *Thực hành & đáp án* ngay trong bài).

[Bài tiếp theo Hàm và kiểm tra dữ liệu](../02-functions-and-validation/README.md)
