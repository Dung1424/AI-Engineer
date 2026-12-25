# Bài 02.02 — Khảo sát CSV và kiểm tra giao ước dữ liệu

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

*"Rác vào thì rác ra" (Garbage in, garbage out).* Trước khi đưa bảng CSV vào model, kỹ sư ML luôn chạy **5 chốt kiểm tra dữ liệu (Data Validation)** — giống hệt `dataset.py` trong **Repo 08 & Repo 09**:

| Chốt kiểm tra | Mục đích | Hành động chuẩn |
| --- | --- | --- |
| **1. Schema & kiểu dữ liệu** | Đủ tên cột bắt buộc, cột số không lẫn chuỗi `"N/A"` | Chặn ngay bằng lỗi rõ ràng (`422`) |
| **2. Thiếu nhãn (`y` bị `NaN`)** | Không có đáp án thật để học | **Bỏ khỏi tập train** (KHÔNG điền bừa bằng lớp phổ biến!) |
| **3. Thiếu đặc trưng (`X` bị `NaN`)** | Khách quên điền 1 ô | Giữ lại hàng, điền khuyết bằng `SimpleImputer` trong `Pipeline` |
| **4. Bản ghi trùng (Duplicate)** | Kiểm tra trùng nguyên hàng vs cùng ID khác thời điểm | Xóa trùng y hệt; **KHÔNG xóa bừa** 2 bản ghi cùng `ticket_id` nhưng chụp ở 2 thời điểm khác nhau! |
| **5. Giá trị bất hợp lý** | Tuổi âm `-5`, thời lượng `999999`, nhãn lạ | Báo lỗi hoặc lọc theo quy tắc đã thống nhất |

## 2. Chạy thử ngay bằng Python

```python
import pandas as pd
import numpy as np

df = pd.DataFrame({
    "ticket_id": ["T1", "T2", "T3", "T2"],
    "updated_at": ["09:00", "09:05", "09:10", "10:30"],
    "msg_len": [120, np.nan, 45, 210],
    "needs_followup": [1, 0, np.nan, 1],
})

print("Thiếu dữ liệu từng cột:\n", df.isna().sum().to_dict())
print("Trùng toàn bộ hàng:", int(df.duplicated().sum()))
print("Cùng ticket_id nhưng khác thời điểm:", int(df.duplicated(subset=["ticket_id"]).sum()))

# Lọc bỏ hàng thiếu nhãn y (KHÔNG điền giả nhãn!)
clean_df = df.dropna(subset=["needs_followup"])
print("Số hàng hợp lệ để train:", len(clean_df))
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Điền nhãn thiếu `y` bằng lớp phổ biến để "đỡ mất dữ liệu":** Làm vậy là bạn đang **tự bịa đáp án giả** dạy model — thà ít mẫu nhưng nhãn sạch còn hơn nhiều mẫu có nhãn bịa!
- **Xóa sạch trùng `ticket_id` mà không nhìn cột thời gian:** Hai dòng cùng ID có thể là 2 trạng thái cập nhật khác nhau (lúc mới tạo vs lúc khách nhắn thêm).

## Tự làm

**02.02A.** Có nên điền nhãn thiếu bằng lớp phổ biến để giữ mọi hàng train không?

**02.02B.** Hai dòng cùng `ticket_id` nhưng thời điểm khác nhau có nhất thiết là duplicate phải xóa không?

> **Mẹo kiểm nhanh:** Đối chiếu trực tiếp dòng 2 và dòng 4 trong bảng 5 chốt kiểm tra ở Mục 1.

[Lời giải: tìm mã 02.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Biết chạy 5 bước kiểm tra chất lượng CSV, phân biệt rõ xử lý thiếu ở `X` (điền bằng Pipeline) với thiếu ở `y` (loại khỏi train).

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/01-task-contract.md) · [Bài tiếp](../../02-data-and-splitting/lessons/03-missing-values-and-encoding.md)
