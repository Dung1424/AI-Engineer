# Bài 03.03 — Một training step đúng thứ tự

## 1. Năm dòng code kinh điển của mọi vòng huấn luyện PyTorch

Dù bạn đang train mạng phân loại chữ số 8×8 hay fine-tune một mô hình ngôn ngữ lớn, **trái tim của mỗi bước học** luôn tuân theo đúng 5 nhịp cố định:

```mermaid
flowchart LR
    S1["1. optimizer.zero_grad()<br/>Xóa gradient cũ"] --> S2["2. logits = model(x)<br/>Forward"]
    S2 --> S3["3. loss = loss_fn(logits, y)<br/>Tính sai số"]
    S3 --> S4["4. loss.backward()<br/>Tính gradient mới"]
    S4 --> S5["5. optimizer.step()<br/>Cập nhật trọng số"]
```

Thiếu hoặc đảo sai thứ tự bất kỳ bước nào đều tạo lỗi:
- Thiếu bước 1 (`zero_grad`) → gradient cộng dồn vô hạn.
- Thiếu bước 4 (`backward`) → `.grad` toàn `None`/`0`, bước 5 không làm gì cả.
- **Thiếu bước 5 (`optimizer.step()`)** → dù đã gọi `backward()` tính xong gradient, **trọng số mô hình KHÔNG hề thay đổi!**

## 2. Tự tính tay 1 bước SGD và so nhanh SGD với Adam

Công thức cập nhật của **SGD (Stochastic Gradient Descent)** cực kỳ gọn:

$$w_{\text{new}} = w_{\text{old}} - \eta \cdot \text{grad}$$

Ví dụ: $w = 2$, $\text{grad} = 3$, $\text{lr} = 0.1$:

$$w_{\text{new}} = 2 - 0.1 \times 3 = 2 - 0.3 = \mathbf{1.7}$$

| Optimizer | Cách cập nhật | Khi nào nên dùng? |
| --- | --- | --- |
| **SGD (+ momentum)** | Trừ cùng 1 `lr` cho mọi tham số | Rất mạnh khi đã chỉnh lịch `lr` kỹ (đặc biệt CNN lớn), tốn ít bộ nhớ |
| **Adam / AdamW** | Tự điều chỉnh bước nhảy riêng cho từng tham số nhờ trung bình động bậc 1 & bậc 2 của gradient | **Mặc định khởi đầu tốt nhất** cho hầu hết bài toán DL và Transformer (hội tụ nhanh, ít kén `lr`) |

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng phép tính tay `w = 2, grad = 3, lr = 0.1` và so sánh tốc độ hội tụ 10 bước giữa SGD với một bộ cập nhật có đà (momentum):

```python
# 1. Tự kiểm chứng 1 bước SGD: w=2, grad=3, lr=0.1
w, grad, lr = 2.0, 3.0, 0.1
w_new = w - lr * grad
print(f"1 bước SGD: w_old={w} - {lr}*{grad} = {w_new:.2f}")

# 2. Chạy 6 bước tối ưu hóa bài toán L(w) = (w - 5)^2 từ w=0
w_sgd = 0.0
for step in range(1, 7):
    g = 2.0 * (w_sgd - 5.0)
    w_sgd = w_sgd - 0.2 * g
    loss = (w_sgd - 5.0) ** 2
    print(f"Step {step}: grad={g:6.2f} -> w={w_sgd:6.3f} | loss={loss:6.4f}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Project chữ số cuối Chặng 4 (`digit-dl-train`):** Dùng `Adam` với `lr = 1e-3` trong đúng vòng lặp 5 dòng ở trên — bạn có thể đọc thẳng tệp huấn luyện của project và nhận ra ngay từng bước.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên truyền `model.parameters()` mới vào optimizer sau khi thay head hoặc chuyển sang GPU:** Nếu bạn thay `model.fc = nn.Linear(512, 10)` *sau* khi đã khởi tạo `optimizer = Adam(model.parameters())`, lớp `fc` mới sẽ không nằm trong danh sách của optimizer và không bao giờ học!

## 6. Tự kiểm tra

**03.03A.** w=2, grad=3, SGD lr=0.1 cho w mới bao nhiêu?

**03.03B.** Quên optimizer.step nhưng vẫn gọi backward thì model có chắc được cập nhật không?

---

**Đáp án ngắn:**

- **03.03A:** $w_{\text{new}} = 2 - 0.1 \times 3 = \mathbf{1.7}$.
- **03.03B:** **Không.** `backward()` chỉ điền giá trị vào `.grad`; nếu không gọi `optimizer.step()`, trọng số mô hình giữ nguyên không đổi.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/02-autograd-and-gradients.md) · [Bài tiếp](../../03-autograd-and-training/lessons/04-full-training-loop.md)
