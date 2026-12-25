# Bài 08.06 — Hoàn thành chặng: tự làm một vòng và giải thích được

## 1. Dấu hiệu bạn đã thực sự làm chủ Chặng 3

Hoàn thành Chặng 3 **không** có nghĩa là thuộc lòng công thức của 15 thuật toán. Bạn sẵn sàng bước sang Chặng 4 (Deep Learning) khi có thể **tự tay chạy trọn một vòng end-to-end** và bảo vệ từng quyết định trước đồng nghiệp:

```mermaid
flowchart LR
    S1["1. Hợp đồng bài toán<br/>(Đầu vào hợp lệ theo thời điểm)"] --> S2["2. Split sạch & Baseline<br/>(Khóa Test + Split Manifest)"]
    S2 --> S3["3. Pipeline trong CV<br/>(Chống data leakage)"]
    S3 --> S4["4. Threshold trên Val<br/>(Tách score & hành động)"]
    S4 --> S5["5. Bundle + API + Test<br/>(Khớp offline ↔ online)"]
```

## 2. Những bằng chứng kiểm chứng ngoài Train Score

Nếu ai đó hỏi *"Làm sao tôi tin project ML của bạn đáng tin cậy?"*, chỉ đưa ra Train Score là vô giá trị. Dưới đây là những bằng chứng kiểm chứng cốt lõi mà một kỹ sư ML chuyên nghiệp luôn trưng ra được:

1. **Bằng chứng không rò rỉ dữ liệu (`split_manifest.json`):** Xác nhận 0 ID trùng nhau giữa `train / val / test` và toàn bộ tiền xử lý nằm trong `Pipeline`.
2. **Kết quả so sánh với Baseline trên CV và tập Test giữ riêng:** Cho thấy mô hình thực sự vượt trội quy tắc đơn giản, kèm độ ổn định giữa các fold (`mean ± std`).
3. **Báo cáo phân tích lỗi theo lát cắt & Model Card:** Minh bạch mô hình đang yếu ở nhóm nào, giới hạn dữ liệu là gì.
4. **Bộ test tự động khớp dự đoán offline–online (`pytest`):** Chứng minh API `/predict` nạp đúng bundle (`pipeline + threshold + version`) và trả kết quả trùng khớp hoàn toàn với đánh giá offline.

## 3. Cây cầu nối sang Chặng 4 (Deep Learning) và các hệ thống AI lớn

Khi sang Chặng 4, mô hình thay đổi từ cây quyết định/hồi quy sang **mạng nơ-ron (PyTorch)**, nhưng **toàn bộ kỷ luật khoa học của Chặng 3 giữ nguyên 100%**:

- Thay vì chỉnh `C` hay `max_depth`, bạn sẽ chỉnh `learning_rate`, `batch_size`, `weight_decay`, kiến trúc mạng.
- **Vẫn tuyệt đối KHÔNG được dùng tập `Test` để thử nhiều `learning_rate` rồi báo điểm tốt nhất như kết quả độc lập!** Mọi vòng chọn siêu tham số và dừng sớm (*early stopping*) phải thực hiện trên `Validation`; tập `Test` chỉ mở sau khi đã chốt mô hình cuối cùng.

## 4. Tự chạy checklist nghiệm thu cuối Chặng 3

Bạn có thể mở terminal tại thư mục `03-machine-learning/` và chạy trọn bộ xác minh:

```bash
# 1. Tự kiểm tra bài tập cả 8 phần
python check_exercises.py --all

# 2. Huấn luyện lại project từ đầu và sinh đầy đủ báo cáo + bundle
ticket-ml-train

# 3. Chạy toàn bộ bộ test tự động kiểm tra split, pipeline và API
python -m pytest project/tests -q

# 4. (Tùy chọn) Bật API cục bộ để gửi thử request JSON
python -m uvicorn ticket_ml.api:app --host 127.0.0.1 --port 8001
```

Hoặc chạy thử nhanh đoạn script tổng kết checklist kiểm chứng ngay tại đây:

```python
checklist = [
    ("Hợp đồng dữ liệu & thời điểm dự đoán", True),
    ("Tách Train / Val / Test có split_manifest.json", True),
    ("Tiền xử lý gói trong Pipeline (không leakage)", True),
    ("Chọn ngưỡng trên Val, mở Test đúng 1 lần", True),
    ("Đóng gói pipeline + threshold + version & test khớp API", True),
]

passed = sum(1 for _, ok in checklist if ok)
for idx, (item, ok) in enumerate(checklist, start=1):
    status = "ĐẠT" if ok else "CHƯA"
    print(f"[{status}] {idx}. {item}")
print(f"\nTổng kết: {passed}/{len(checklist)} tiêu chí sẵn sàng sang Chặng 4 — Deep Learning!")
```

## 5. Tự kiểm tra

**08.06A.** Nêu ba bằng chứng ngoài train score để chứng minh project có thể kiểm chứng.

**08.06B.** Khi chuyển sang mạng nơ ron, có được dùng test để thử learning rate nhiều lần rồi báo score tốt nhất như độc lập không?

---

**Đáp án ngắn:**

- **08.06A:** Có thể nêu bất kỳ ba bằng chứng trong số: (1) tệp `split_manifest.json` chứng minh `train/val/test` không trùng ID, (2) điểm CV và điểm trên tập `test` giữ riêng so với baseline, (3) báo cáo phân tích lỗi theo lát cắt + `model_card.md`, và (4) bộ test tự động (`pytest`) chứng minh API trả kết quả khớp dự đoán offline từ cùng bundle có phiên bản.
- **08.06B:** **Không.** Kỷ luật đánh giá không đổi khi sang mạng nơ-ron: dùng tập `test` để thử nhiều `learning_rate` sẽ làm mô hình overfit vào `test`, khiến điểm tốt nhất bị lạc quan giả và không còn là đánh giá độc lập (chọn `learning_rate` phải làm trên `validation`).

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/05-api-request-flow.md)
