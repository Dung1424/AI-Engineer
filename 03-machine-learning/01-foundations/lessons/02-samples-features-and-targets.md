# Bài 01.02 — Mẫu, đặc trưng, nhãn và thời điểm quan sát

> **Thử bấm nút “Lỗi 2: Dùng cột tương lai” ở khung Mô phỏng phía trên** để thấy rõ vì sao câu hỏi *"thông tin này đã tồn tại lúc dự đoán chưa?"* quan trọng hơn cả chọn thuật toán!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Mọi bài toán Machine Learning trên dữ liệu bảng đều quy về đúng 2 khối dữ liệu:

| Ký hiệu | Tên gọi | Shape chuẩn | Ví dụ trên 120 ticket (4 cột đặc trưng) |
| --- | --- | --- | --- |
| **`X`** | Ma trận **Đặc trưng (Features)** — thông tin đầu vào | `(số_mẫu, số_đặc_trưng)` | `(120, 4)` — hàng là ticket, cột là kênh, độ dài, ưu tiên, số lần mở |
| **`y`** | Vector **Nhãn / Mục tiêu (Target)** — đáp án cần đoán | `(số_mẫu,)` | `(120,)` — `1` (cần theo dõi gấp) hoặc `0` (bình thường) |

## 2. Nguyên tắc vàng: Thời điểm dự đoán (Prediction Time)

Mỗi cột đưa vào `X` đều phải vượt qua **1 bài kiểm tra duy nhất**:
> *"Tại đúng khoảnh khắc mô hình phải bấm nút dự đoán ngoài đời thực, cột này đã có sẵn chưa?"*

- **Hợp lệ (đã biết lúc tạo ticket):** Kênh gửi (`email`/`chat`), độ dài tin nhắn, hạng khách VIP, lịch sử mua trước đó.
- **CẤM DÙNG (Rò rỉ tương lai — Target Leakage):** *Số lần nhân viên gọi lại sau khi đóng ticket*, *thời gian xử lý xong ticket*, *mã trạng thái đã hoàn tiền* — vì lúc ticket vừa mới tạo làm gì có các cột đó!

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

# Mô phỏng 120 ticket với 4 đặc trưng đầu vào và 1 nhãn nhị phân
rng = np.random.default_rng(42)
X = rng.normal(size=(120, 4))
y = rng.integers(0, 2, size=(120,))

print("X.shape (mẫu, đặc trưng):", X.shape)
print("y.shape (nhãn từng mẫu) :", y.shape)
assert X.shape[0] == y.shape[0], "Số mẫu X và y bắt buộc phải bằng nhau!"
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Trộn `ticket_id` hoặc cột đáp án vào `X`:** `ticket_id` tăng dần theo thời gian có thể làm model "học vẹt" số thứ tự thay vì hiểu nội dung thật.
- **Lẫn `X` 1 chiều `(120,)` với 2 chiều `(120, 1)`:** Trong `scikit-learn`, `X` luôn bắt buộc là mảng 2D kể cả khi chỉ có đúng 1 cột đặc trưng.

## Tự làm

**01.02A.** Có `120` ticket, mỗi ticket `4` đặc trưng. `X` và `y` cho một mục tiêu nhị phân có shape nào?

**01.02B.** Cột *số lần khách đã được gọi lại sau khi đóng ticket* có nên dùng để dự đoán ngay lúc tạo ticket không?

> **Mẹo kiểm nhanh:** Câu A đối chiếu bảng `X` `(n, d)` và `y` `(n,)`; câu B kiểm tra xem cột đó tồn tại *trước* hay *sau* thời điểm dự đoán.

[Lời giải: tìm mã 01.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Xác định đúng shape `(n, d)` của `X`, `(n,)` của `y` và loại bỏ ngay mọi cột chứa thông tin tương lai trước khi train.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/01-what-learning-means.md) · [Bài tiếp](../../01-foundations/lessons/03-types-of-learning.md)
