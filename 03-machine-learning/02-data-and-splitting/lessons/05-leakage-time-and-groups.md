# Bài 02.05 — Rò rỉ dữ liệu, thời gian và nhóm đối tượng

> **Bấm qua lại cả 3 nút ở khung Mô phỏng “Split & Leakage” phía trên** để khắc sâu 2 kiểu rò rỉ dữ liệu làm sập nhiều dự án ML nhất ngoài thực tế!

## 1. Hiểu nhanh: Vì sao model đạt 99% lúc Test mà ra đời thật lại đoán sai bét?

Hầu hết các cú "sốc điểm số" từ 99% rơi xuống 55% khi lên production đều đến từ **Rò rỉ dữ liệu (Data Leakage)** — tức là mô hình đã **vô tình nhìn thấy đáp án hoặc bản sao của tập Test** trong lúc học!

| Kiểu rò rỉ | Dấu hiệu dễ dính | Cách phòng chống chuẩn |
| --- | --- | --- |
| **1. Rò rỉ đặc trưng tương lai** | Đưa cột chỉ xuất hiện *sau* thời điểm dự đoán (ví dụ `doanh_thu_tháng_sau`, `số_lần_gọi_lại`) vào `X` | Loại bỏ bằng tay ngay từ bước **Hợp đồng bài toán** (`Pipeline` KHÔNG tự phát hiện được cột này!) |
| **2. Rò rỉ tiền xử lý** | `fit()` Scaler/Imputer trên toàn bộ bảng trước khi tách Train/Test | Đóng gói toàn bộ vào `Pipeline`, chỉ `fit()` trong Train/Fold |
| **3. Rò rỉ theo nhóm (Group)** | Cắt 10 đoạn âm thanh từ **cùng 1 cuộc gọi** (hoặc nhiều ảnh của **cùng 1 khách**) rồi chia ngẫu nhiên vào cả Train và Test | Dùng **`GroupKFold` / `GroupShuffleSplit`** để mọi mẫu của cùng 1 đối tượng chỉ nằm ở 1 phía! |
| **4. Rò rỉ theo thời gian (Time)** | Trộn ngẫu nhiên (`shuffle`) chuỗi dữ liệu theo ngày/giờ để dự báo tương lai | Chia tuần tự **Quá khứ (Train) → Tương lai (Val/Test)** có khoảng bỏ cách (như **Repo 09**!) |

## 2. Chạy thử ngay bằng Python: So `train_test_split` thường với `GroupShuffleSplit`

```python
import numpy as np
from sklearn.model_selection import GroupShuffleSplit

# 12 đoạn audio thuộc 4 cuộc gọi khác nhau (mỗi cuộc gọi cắt làm 3 đoạn)
call_ids = np.array(["C1", "C1", "C1", "C2", "C2", "C2", "C3", "C3", "C3", "C4", "C4", "C4"])
X = np.arange(12).reshape(-1, 1)

splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
tr_idx, te_idx = next(splitter.split(X, groups=call_ids))

train_calls = set(call_ids[tr_idx])
test_calls = set(call_ids[te_idx])
print("Cuộc gọi trong Train:", sorted(train_calls))
print("Cuộc gọi trong Test :", sorted(test_calls))
print("Giao giữa Train & Test (phải rỗng!):", train_calls & test_calls)
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Tin tưởng tuyệt đối vào `Pipeline` là "miễn nhiễm leakage":** `Pipeline` chỉ chống **rò rỉ tiền xử lý** (`StandardScaler`/`Imputer`); nếu bạn tự đưa cột `doanh_thu_sau_ngay_du_bao` vào `X` thì `Pipeline` vẫn hồn nhiên mang nó vào train!

## Tự làm

**02.05A.** Cắt `10` đoạn từ cùng cuộc gọi rồi chia ngẫu nhiên vào train/test có phù hợp để đánh giá cuộc gọi mới không?

**02.05B.** Một `Pipeline` đã có `StandardScaler` có tự ngăn cột *doanh thu sau ngày dự báo* bị đưa vào `X` không?

> **Mẹo kiểm nhanh:** Câu A đối chiếu dòng 3 (Group Leakage — model nhận ra giọng người/tiếng nền quen từ cùng cuộc gọi); câu B đối chiếu mục Cạm bẫy ngay phía trên.

[Lời giải: tìm mã 02.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhận diện nhanh cả 4 dạng Data Leakage (tương lai, tiền xử lý, nhóm, thời gian) và chọn đúng chiến lược split cho từng loại dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/04-train-validation-test.md) · [Bài tiếp](../../03-regression/lessons/01-baselines.md)
