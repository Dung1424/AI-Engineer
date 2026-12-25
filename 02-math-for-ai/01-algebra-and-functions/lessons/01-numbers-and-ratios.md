# Bài 01.01 — Số, đơn vị và tỷ lệ

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Mỗi khi đọc một báo cáo AI như *"mô hình bắt đúng 95%"* hay *"lưu lượng tăng 25%"*, con số phần trăm sẽ **vô nghĩa nếu bạn không biết mẫu số là nhóm nào**:

- **Trong kiểm duyệt dữ liệu (Repo 04, Repo 09):** "5% ảnh hỏng" trên 200 ảnh là **10 ảnh**, nhưng trên 100.000 ảnh là **5.000 ảnh**.
- **Trong đánh giá mô hình:** "tăng từ 20% lên 25%" là tăng **5 điểm phần trăm**, nhưng xét tương đối là tăng tới **25%** so với mức cũ (`5 / 20`).

| Cách viết | Ý nghĩa trên 200 ảnh | Lưu ý khi code Python |
| --- | --- | --- |
| Phân số `10 / 200` = `1 / 20` | 10 ảnh lỗi trong tổng 200 ảnh | Luôn kiểm tra mẫu số `> 0` trước khi chia |
| Thập phân `0.05` | Dạng chuẩn để tính toán | Python dùng `0.05`, không viết `5%` |
| Phần trăm `5%` | Dạng dễ đọc cho người dùng | Khi hiển thị mới nhân `100` |

## 2. Tính tay từng bước: Tăng vs Giảm không cùng mẫu số

Một lỗi rất nhiều người nhầm là nghĩ *"tăng từ 80 lên 100 rồi giảm từ 100 về 80 thì tỷ lệ như nhau"*. Nhìn bảng đối chiếu dưới đây sẽ thấy rõ ngay vì sao khác nhau:

| Tình huống | Mức cũ | Mức mới | Chênh lệch có dấu | Tỷ lệ thay đổi (`chênh / mức cũ`) |
| --- | ---: | ---: | ---: | ---: |
| Tăng khách hàng | 80 | 100 | `+20` | `+20 / 80 = +0.25` (**+25%**) |
| Giảm về lại ban đầu | 100 | 80 | `-20` | `-20 / 100 = -0.20` (**-20%**) |

**Tính ngược tìm tổng nhóm:** Nếu biết `10` ảnh lỗi chiếm `5%` (`0.05`), tổng số ảnh là `10 / 0.05 = 200`.

## 3. Số âm & Thứ tự phép toán

- Số âm biểu diễn giá trị dưới mốc `0` (ví dụ nhiệt độ `-3°C`, sai số dự đoán `-20` đơn). Trên trục số, **`-3` lớn hơn `-5`** vì gần `0` hơn.
- Trị tuyệt đối `abs(-3) = 3` chỉ giữ **độ lớn** (rất hay dùng trong sai số MAE của AI).
- Thứ tự tính: **Ngoặc `()` → Lũy thừa `**` → Nhân/Chia `* /` → Cộng/Trừ `+ -`**.
  - `(2 + 4) / 3 = 2.0` khác hẳn `2 + 4 / 3 ≈ 3.333`.

## 4. Chạy thử ngay bằng Python

Bấm **Chạy thử** để kiểm tra tỷ lệ lỗi, phần trăm thay đổi hai chiều và sai biệt do dấu ngoặc:

```python
total_images = 200
broken_images = 10
error_rate = broken_images / total_images
print(f"Lỗi: {broken_images}/{total_images} ({error_rate * 100:.1f}%)")

up_pct = (100 - 80) / 80
down_pct = (80 - 100) / 100
print(f"80 -> 100: {up_pct:+.1%} | 100 -> 80: {down_pct:+.1%}")
print("Có ngoặc:", (2 + 4) / 3, "| Không ngoặc:", round(2 + 4 / 3, 3))
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Báo mỗi phần trăm mà giấu mẫu số:** Luôn viết `"10/200 ảnh lỗi (5%)"` thay vì chỉ ghi `"5% lỗi"`.
- **Quên bảo vệ phép chia cho `0`:** Khi lọc một nhóm rỗng (`total == 0`), công thức tỷ lệ sẽ làm sập chương trình (`ZeroDivisionError`).

## Tự làm

**01.01A.** Có 12 bản ghi lỗi trong 300 bản ghi. Tính tỷ lệ lỗi và số bản ghi tốt.

**01.01B.** Một đại lượng giảm từ 120 còn 90. Tính thay đổi có dấu và tỷ lệ thay đổi so với mức cũ.

> **Mẹo kiểm nhanh:** Câu A chia `12 / 300`; câu B lấy `(90 - 120) / 120` (nhớ giữ dấu âm!).

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự đổi được phân số, số thập phân, phần trăm và nói rõ mẫu số cùng đơn vị khi đọc một chỉ số.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/02-variables-and-expressions.md)
