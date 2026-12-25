# Bài 05 Làm sạch và nhóm dữ liệu với pandas

**Mục tiêu:** nhìn một bảng dữ liệu, phát hiện dòng lỗi và thống kê phần hợp lệ. NumPy phù hợp với mảng số thuần túy; **pandas** bổ sung bảng có tên cột (`DataFrame`) và cột dữ liệu (`Series`) cực kỳ mạnh để làm sạch dữ liệu trước khi đưa vào Machine Learning.

> **Thử bật tắt bộ lọc ở Phòng thí nghiệm Python & Dữ liệu bên trên:** chọn tab **Pandas Lọc & Nhóm**, thử bỏ tích **Lọc bỏ bản ghi lỗi** hoặc **Khử trùng lặp** để thấy bảng tổng hợp `groupby("region")` lập tức lệch số!

## Đọc và lọc theo đúng thứ tự

```mermaid
flowchart LR
    R["Đọc CSV thô<br/>(dtype=str, keep_default_na=False)"] --> N["1. Ép điểm sang số<br/>pd.to_numeric(..., errors='coerce')"]
    N --> F["2. Lọc miền hợp lệ<br/>score.between(0, 10)"]
    F --> D["3. Loại trùng theo id<br/>drop_duplicates(subset='id', keep='first')"]
    D --> G["4. Thống kê nhóm<br/>groupby('group')['score'].mean()"]
```

**Vì sao thứ tự Bước 2 (lọc lỗi) TRƯỚC Bước 3 (khử trùng) cực kỳ quan trọng?**
- Nếu mã `id = 10` xuất hiện 2 lần: dòng đầu bị nhập sai điểm (`"abc"`), dòng sau nhập đúng (`8.0`).
- Nếu bạn khử trùng *trước* khi lọc lỗi → `keep="first"` sẽ giữ lại dòng `"abc"` rồi bước sau xóa luôn, làm mất oan dữ liệu sạch của `id = 10`!
- Lọc hợp lệ trước rồi mới `drop_duplicates(subset="id", keep="first")` đảm bảo luôn giữ bản ghi **hợp lệ đầu tiên** của mỗi mã!
- Luôn gọi `.copy()` khi tạo bảng làm việc mới để không âm thầm sửa đổi `DataFrame` gốc của người gọi.

## Thực hành chạy thử ngay trong bài

```python
import pandas as pd

raw = pd.DataFrame([
    {"id": "1", "group": "A", "score": "8"},
    {"id": "2", "group": "A", "score": "6"},
    {"id": "3", "group": "B", "score": "abc"},   # dòng đầu của id=3 bị lỗi!
    {"id": "3", "group": "B", "score": "7"},     # dòng sau của id=3 hợp lệ
    {"id": "3", "group": "B", "score": "9"},     # trùng id=3 (bị loại)
    {"id": "4", "group": "B", "score": "12"},    # ngoài miền [0, 10]
])

work = raw.copy()
work["score"] = pd.to_numeric(work["score"], errors="coerce")
clean = work.loc[work["score"].between(0, 10)].drop_duplicates(subset="id", keep="first")

print("Các dòng sạch giữ lại:\n", clean.to_string(index=False))
print("\nTrung bình theo nhóm:", clean.groupby("group")["score"].mean().to_dict())
```

## Thống kê theo nhóm

```bash
python 05-pandas/example.py
```

Kết quả: 9 dòng đầu vào; 2 điểm thiếu/không chuyển được; sau loại điểm ngoài miền và trùng mã còn 5 dòng. Trung bình `7.0`; hai nhóm A và B đều trung bình `7.0`. Không nhầm “2 ô thiếu/sai kiểu” với “4 dòng bị loại” vì còn hai loại lỗi khác.

## Bài tự làm

Trong `exercises.py`, viết `clean_data(df)` trả `DataFrame` mới có `score` là số trong `[0, 10]`, không trùng `id` và không làm đổi bảng gốc. Bài này giả định `id/name/group` đã đầy đủ; dự án cuối chặng mới kiểm tra các trường đó.

Viết `mean_by_group(clean_df)` trả `{"A": 7.0, "B": 7.0}` cho bộ mẫu. Nếu không còn hàng hợp lệ thì hàm trả `dict` rỗng.

```bash
python check_exercises.py --lesson 05
```

Bạn đạt bài khi giải thích được thứ tự lọc rồi loại trùng, và cho thấy bảng đầu vào chưa bị sửa. Đối chiếu **đáp án** (mở tab *Thực hành & đáp án* ngay trong bài) sau khi thử.

[Bài tiếp theo Dự án cuối chặng](../06-csv-pipeline/README.md)
