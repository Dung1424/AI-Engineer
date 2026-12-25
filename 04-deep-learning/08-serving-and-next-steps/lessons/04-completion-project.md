# Bài 08.04 — Tự hoàn thành một vòng Deep Learning

## 1. Quy tắc vàng khi quyết định có giữ một thay đổi hay không

Trong quá trình cải tiến mô hình (đổi kiến trúc, tăng số lớp, chỉnh `lr`, thêm augmentation), bạn sẽ rất hay gặp tình huống:

- Thay đổi mới làm **`train_loss` giảm mạnh hơn**,
- **NHƯNG `validation_loss` / `validation_acc` lại XẤU ĐI!**

**Quyết định dứt khoát: KHÔNG giữ thay đổi đó!** Train loss thấp hơn trong khi Validation xấu hơn là dấu hiệu kinh điển của **overfitting mạnh hơn** — mô hình chỉ đang học thuộc lòng tập Train giỏi hơn chứ tổng quát hóa kém hơn. Mọi quyết định giữ hay bỏ thay đổi đều phải dựa trên bằng chứng cải thiện **Validation** (và chi phí/độ ổn định hợp lý).

## 2. Không chỉ "chạy lệnh train ra kết quả" — 5 điều bạn PHẢI giải thích được

Chạy thành công `digit-dl-train` chỉ mất 10 giây. Điều biến bạn thành một **AI Engineer thực thụ** là khả năng giải thích rõ ràng các trụ cột sau ngoài việc lệnh chạy không lỗi:

```mermaid
flowchart TD
    OK["Chạy lệnh train thành công"] --> E1["1. Hợp đồng dữ liệu & Split sạch<br/>(tại sao chia như vậy, giới hạn domain là gì)"]
    OK --> E2["2. Đường đi Shape & Training Loop<br/>(zero_grad → forward → loss → backward → step)"]
    OK --> E3["3. Tiêu chí chọn Checkpoint trên Validation<br/>(so sánh với Baseline, giữ Test cho bước cuối)"]
    OK --> E4["4. Phân tích lỗi cụ thể<br/>(Confusion Matrix, vì sao hay nhầm cặp số đó)"]
    OK --> E5["5. Nhất quán Artifact & API<br/>(cùng preprocessing, model.eval + inference_mode, test khớp offline↔HTTP)"]
```

## 3. Tự chạy trọn vòng nghiệm thu Chặng 4

Tại thư mục `04-deep-learning/`, chạy đủ bộ 4 lệnh để tự xác minh toàn bộ chặng:

```bash
# 1. Kiểm tra toàn bộ 14 hàm bài tập của 8 phần
python check_exercises.py --all

# 2. Huấn luyện TinyCNN + Baseline và xuất artifact
digit-dl-train
digit-dl-export

# 3. Chạy bộ kiểm thử tự động của project và API
python -m pytest project/tests -q

# 4. (Tùy chọn) Mở API cục bộ và thử upload ảnh tại /docs
python -m uvicorn digit_dl.api:app --host 127.0.0.1 --port 8002
```

Hoặc chạy thử nhanh bộ quyết định giữ/bỏ thí nghiệm dưới đây ngay trong bài học:

```python
runs = [
    {"name": "baseline_cnn", "train_loss": 0.14, "val_loss": 0.18, "val_acc": 0.955},
    {"name": "deeper_no_reg", "train_loss": 0.02, "val_loss": 0.31, "val_acc": 0.931},
    {"name": "cnn_with_aug", "train_loss": 0.11, "val_loss": 0.13, "val_acc": 0.972},
]

best = min(runs, key=lambda r: r["val_loss"])
for r in runs:
    decision = "GIỮ (Val tốt nhất)" if r["name"] == best["name"] else "LOẠI"
    print(f"{r['name']:15s} | train_loss={r['train_loss']:.2f} | val_loss={r['val_loss']:.2f} | val_acc={r['val_acc']:.1%} -> {decision}")
```

## 4. Tự kiểm tra

**08.04A.** Một thay đổi làm train loss thấp hơn nhưng validation xấu hơn có đủ lý do giữ không?

**08.04B.** Nêu ba điều bạn phải giải thích được ngoài việc chạy lệnh train thành công.

---

**Đáp án ngắn:**

- **08.04A:** **Không.** Đó là dấu hiệu overfit nặng hơn; không có lý do gì để giữ một thay đổi làm giảm khả năng tổng quát hóa trên validation.
- **08.04B:** Có thể nêu bất kỳ ba điều nào trong số: (1) hợp đồng dữ liệu, cách chia train/val/test và giới hạn phạm vi áp dụng; (2) cơ chế chọn checkpoint bằng validation và so sánh với baseline; (3) phân tích các ca lỗi chính từ confusion matrix; (4) cách giữ đồng bộ preprocessing/classes giữa train và API kèm bài test khớp offline–online.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/03-tests-and-serving-consistency.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/05-architecture-map-and-next-stage.md)
