# Bài 04.02 — Chọn checkpoint bằng validation, giữ test cho cuối

## 1. Tại sao epoch cuối cùng thường KHÔNG phải mô hình tốt nhất?

Khi huấn luyện mạng nơ-ron nhiều epoch, `train_loss` thường tiếp tục giảm gần về `0`, nhưng `val_loss` sẽ giảm tới một đáy rồi **bắt đầu ngóc đầu đi lên** khi mạng chuyển sang học thuộc lòng nhiễu của tập Train.

> **Thử kéo trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Đường học & Checkpoint**, kéo thanh `Dropout` về `0.0` để nhìn đường **Val Loss (màu cam)** chạm đáy ở điểm chấm xanh lá **Best Val** rồi bật tăng ngược trở lại ở các epoch cuối!

Ví dụ: sau 4 epoch, bạn ghi nhận lịch sử `val_loss = [0.8, 0.5, 0.6, 0.7]`:
- Epoch 1: `0.8` → lưu tạm làm best (`0.8`)
- **Epoch 2: `0.5` → nhỏ nhất! Lưu làm Best Checkpoint**
- Epoch 3: `0.6` → xấu hơn `0.5`, không ghi đè
- Epoch 4: `0.7` → tiếp tục xấu hơn

Kết thúc huấn luyện, ta **khôi phục đúng trọng số của Epoch 2** rồi mới chấm đúng 1 lần trên tập `Test`!

## 2. Phân biệt hai loại Checkpoint: Phục vụ (Inference) vs Nối tiếp huấn luyện (Resume)

| Loại Checkpoint | Cần lưu những gì? | Dùng khi nào? |
| --- | --- | --- |
| **Inference Checkpoint** | `model.state_dict()` + `classes` + thông số preprocessing + `version` | Đóng gói mang ra API phục vụ dự đoán |
| **Training Resume Checkpoint** | `model.state_dict()` + **`optimizer.state_dict()`** + `scheduler.state_dict()` + `epoch` + `best_val_loss` | Nối lại một quá trình train bị ngắt giữa chừng |

**Điểm rất hay bị sót:** Với các optimizer có bộ nhớ trạng thái như **Adam / AdamW** (lưu trung bình động bậc 1 `m` và bậc 2 `v` cho từng tham số), **chỉ lưu weights (`model.state_dict()`) KHÔNG đủ để nối tiếp chính xác trạng thái huấn luyện bị ngắt!** Nếu thiếu `optimizer.state_dict()`, Adam khởi động lại từ trạng thái rỗng làm đường loss giật mạnh ngay khi resume.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa vòng chọn Best Checkpoint theo `val_loss` trên ví dụ `[0.8, 0.5, 0.6, 0.7]`:

```python
val_losses = [0.8, 0.5, 0.6, 0.7]
best_loss = float("inf")
best_epoch = -1
best_state = None

for epoch, v_loss in enumerate(val_losses, start=1):
    fake_weights = {"epoch_snapshot": epoch}
    if v_loss < best_loss:
        best_loss = v_loss
        best_epoch = epoch
        best_state = dict(fake_weights)
        note = "-> LƯU BEST CHECKPOINT"
    else:
        note = "(giữ nguyên best cũ)"
    print(f"Epoch {epoch}: val_loss={v_loss:.2f} {note}")

print(f"\nChốt dùng Epoch {best_epoch} (val_loss={best_loss:.2f}) -> state={best_state}")
```

## 4. Liên hệ thực tế với các Repo AI

- Khi huấn luyện các mô hình thực tế nhiều giờ (như fine-tune YOLO cho bài toán camera giao thông hoặc fine-tune LLM), mọi framework chuyên nghiệp đều tự lưu song song `best.pt` (theo metric Validation tốt nhất) và `last.pt` (chứa đủ `optimizer_state` để resume nếu mất điện hoặc hết giờ GPU).

## 5. Lỗi hay gặp ngoài thực tế

- **Lưu tham chiếu nông `best_weights = model.state_dict()` trong RAM:** Ở PyTorch, `state_dict()` trả về view trỏ thẳng vào tensor đang cập nhật — đến epoch 4 nó sẽ bị ghi đè mất trọng số epoch 2! Luôn dùng `copy.deepcopy(model.state_dict())` hoặc `torch.save(...)` ra đĩa.

## 6. Tự kiểm tra

**04.02A.** Validation loss [0.8,0.5,0.6,0.7] chọn epoch nào?

**04.02B.** Chỉ lưu weights có đủ để tiếp tục chính xác trạng thái Adam bị ngắt không?

---

**Đáp án ngắn:**

- **04.02A:** Chọn **Epoch 2** vì đạt `val_loss = 0.5` thấp nhất.
- **04.02B:** **Không.** Adam duy trì các biến trạng thái động lượng bậc 1 và bậc 2 (`m, v`) và bộ đếm bước cho từng tham số; muốn tiếp tục chính xác trạng thái bị ngắt phải lưu thêm `optimizer.state_dict()` (và `scheduler.state_dict()` nếu có).

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/01-train-eval-and-inference.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/03-debug-with-one-batch.md)
