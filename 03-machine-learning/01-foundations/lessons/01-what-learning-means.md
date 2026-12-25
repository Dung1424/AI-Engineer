# Bài 01.01 — Machine Learning học điều gì từ dữ liệu?

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Lập trình truyền thống giống như viết công thức nấu ăn cứng (`if ... else ...`). **Machine Learning (ML)** làm ngược lại: bạn đưa **dữ liệu lịch sử + đáp án**, thuật toán sẽ **tự tìm ra bộ tham số** của quy tắc dự đoán!

```mermaid
flowchart LR
    subgraph C1["Lập trình truyền thống"]
        R1["Luật cứng + Dữ liệu"] --> O1["Kết quả"]
    end
    subgraph C2["Machine Learning"]
        D2["Dữ liệu lịch sử + Nhãn thật"] -->|"Thuật toán học (fit)"| M2["Model (bộ tham số đã học)"]
        M2 -->|"Dự đoán mới (predict)"| O2["Dự báo"]
    end
```

| Khái niệm | Bản chất thật sự | Ví dụ cụ thể |
| --- | --- | --- |
| **Model (Mô hình)** | Công thức / quy tắc có tham số để dự đoán | $\hat{y} = 2x + 1$ (bộ tham số đã học là `w=2, b=1`) |
| **Thuật toán học (Training Algorithm)** | Cách tìm bộ tham số từ dữ liệu train | Gradient Descent, OLS, thuật toán dựng cây quyết định |
| **Inference (Suy luận)** | Dùng model **đã đóng băng** để đoán mẫu mới | Gọi `model.predict(x_new)` — **không tự học thêm!** |

## 2. Khi nào nên dùng ML, khi nào chỉ cần `if/else`?

- **Nên dùng luật cứng (`if/else`):** Quy tắc rõ ràng, bất biến (ví dụ tính thuế VAT 10%, khóa trần hoàn tiền không vượt giá trị đơn trong **Repo 10**).
- **Nên dùng ML:** Quy luật ẩn trong nhiều biến tương tác phức tạp (ví dụ dự báo lượng yêu cầu giờ tới theo tải/độ trễ/tỷ lệ lỗi ở **Repo 09**, hoặc lọc ticket cần ưu tiên theo dõi).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

# Thuật toán học (OLS đơn giản) tự tìm ra w=2, b=1 từ dữ liệu mẫu
x = np.array([1.0, 2.0, 3.0, 4.0])
y = np.array([3.0, 5.0, 7.0, 9.0])
w, b = np.polyfit(x, y, deg=1)
print(f"Tham số thuật toán tìm được: w = {w:.2f}, b = {b:.2f}")

# Gọi predict 100 lần -> tham số (w, b) KHÔNG hề thay đổi!
for x_new in [5.0, 10.0]:
    print(f"predict({x_new}) = {w * x_new + b:.2f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Tưởng model "càng dùng nhiều càng tự thông minh hơn":** Khi đưa model lên API (như **Repo 09**), `predict()` chạy trên trọng số **cố định**. Muốn model học dữ liệu mới phải gom nhãn thật rồi chạy lại chu kỳ huấn luyện (*Retrain*) có kiểm chứng.

## Tự làm

**01.01A.** Phân biệt model `y_hat=2x+1` và thuật toán tìm ra số `2, 1`.

**01.01B.** Một chương trình dự đoán gọi `100` lần có nhất thiết làm model học thêm không?

> **Mẹo kiểm nhanh:** Câu A tách rõ **sản phẩm đầu ra (`w=2, b=1`)** với **quy trình tìm ra nó**; câu B nhớ rằng `predict()` chỉ chạy công thức cố định, không cập nhật trọng số.

[Lời giải: tìm mã 01.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rạch ròi giữa Model, Thuật toán học và bước Inference, đồng thời biết khi nào không cần dùng ML.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-foundations/lessons/02-samples-features-and-targets.md)
