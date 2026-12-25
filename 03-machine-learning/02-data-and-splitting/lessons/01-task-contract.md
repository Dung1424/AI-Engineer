# Bài 02.01 — Định nghĩa bài toán trước khi chọn thuật toán

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

80% dự án ML thất bại ngoài đời **không phải vì chọn sai thuật toán**, mà vì **chưa chốt rõ Hợp đồng bài toán (Task Contract)** trước khi viết code!

Trước khi gõ dòng `import sklearn` đầu tiên, luôn chốt rõ **5 câu hỏi bắt buộc**:

| Mục hợp đồng | Câu hỏi phải trả lời rõ | Ví dụ trên bài toán Ticket |
| --- | --- | --- |
| **1. Đơn vị dự đoán** | 1 hàng dữ liệu đại diện cho cái gì? | 1 phiếu hỗ trợ (`ticket_id`) |
| **2. Thời điểm dự đoán** | Chạy model vào lúc nào? | Ngay giây khách bấm gửi phiếu (chưa có phản hồi nhân viên) |
| **3. Định nghĩa nhãn `y`** | Lớp `1` (dương) nghĩa là gì, khung thời gian bao lâu? | `1` = cần gọi lại/theo dõi trong **24 giờ** (`0` = tự xử lý bình thường) |
| **4. Hành động khi model báo `1`** | Dự đoán xong sẽ làm gì? | Đưa lên hàng ưu tiên của đội CSKH (tối đa 50 phiếu/ngày) |
| **5. Thước đo thành công** | Ưu tiên ít bỏ sót (Recall) hay ít báo nhầm (Precision)? | Ưu tiên **F1 / Recall** trên nhóm lớp `1` (không dùng Accuracy mù quáng!) |

## 2. Đổi định nghĩa nhãn = Đổi hẳn bài toán

- Nếu hôm nay nhãn `1` là *"cần theo dõi trong 1 ngày"* nhưng tuần sau đổi thành *"trong 1 tháng"*, tỷ lệ lớp dương, đặc trưng quan trọng và ngưỡng quyết định **đều thay đổi hoàn toàn** — không thể lấy model cũ dùng lại hay so điểm trực tiếp!
- Nếu không định nghĩa rõ **lớp dương `1` là lớp nào**, câu nói *"Recall đạt 85%"* trở nên vô nghĩa (85% của nhóm Gấp hay 85% của nhóm Bình thường?).

## 3. Chạy thử ngay bằng Python

```python
task_contract = {
    "unit": "1 ticket lúc vừa tạo",
    "positive_class_1": "Cần đội trưởng theo dõi trong 24h",
    "allowed_features": ["channel", "message_len", "is_vip", "prior_tickets_30d"],
    "forbidden_future_cols": ["resolved_at", "callback_count_after_close"],
    "primary_metric": "F1 (positive_class=1)",
}
for k, v in task_contract.items():
    print(f"- {k:22}: {v}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Bắt đầu ngay từ câu "dùng XGBoost hay Deep Learning?":** Chọn thuật toán là bước sau cùng sau khi đã chốt hợp đồng bài toán, nguồn nhãn và baseline.

## Tự làm

**02.01A.** Nếu nhãn thay từ *cần follow-up trong một ngày* sang *trong một tháng*, có còn cùng bài toán như cũ không?

**02.01B.** Vì sao cần ghi lớp dương `1` có nghĩa gì trước khi nói `recall`?

> **Mẹo kiểm nhanh:** Câu A đối chiếu mục 3 trong bảng hợp đồng (đổi khung thời gian làm đổi phân phối nhãn thật); câu B nhớ `Recall = TP / (TP + FN)` luôn gắn vào 1 lớp dương cụ thể.

[Lời giải: tìm mã 02.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự viết được 1 bản Hợp đồng bài toán 5 dòng rõ đơn vị, thời điểm, định nghĩa lớp dương `1` và metric cho bất kỳ bài toán ML nào.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/05-first-model.md) · [Bài tiếp](../../02-data-and-splitting/lessons/02-exploring-and-validating.md)
