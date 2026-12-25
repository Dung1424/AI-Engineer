# Bài 03.01 — Backpropagation: theo đạo hàm qua từng phép tính

## 1. Trực giác của Backpropagation: lần ngược "ai gây ra sai số?"

Khi mạng dự đoán sai một bức ảnh, làm sao biết phải tăng hay giảm từng trọng số trong hàng triệu trọng số?

**Backpropagation** chẳng qua là **quy tắc dây chuyền (Chain Rule)** từ Chặng 2 chạy ngược từ cuối (`Loss`) về đầu (`w, b`): mỗi phép tính chỉ cần biết *đạo hàm cục bộ của riêng nó* rồi nhân với tín hiệu lỗi gửi ngược từ bước phía sau.

```mermaid
flowchart LR
    W["w, b"] -->|"Forward: y_hat = w*x + b"| E["e = y_hat - y"]
    E -->|"Forward: L = e^2"| L["Loss L"]
    L -.->|"Backward: dL/de = 2e"| E
    E -.->|"Backward: dL/dw = 2e * x<br/>dL/db = 2e"| W
```

> **Thử bấm trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Autograd & 1 Step** — đúng bài toán `x=1, y=3, w=1, b=0, L=(w*x+b-y)^2`! Bấm **Chạy 1 Step** để xem gradient kéo `w, b` về mục tiêu như thế nào.

## 2. Tự tính tay từng bước với $x = 1, y = 3, w = 1, b = 0$

1. **Forward:**
   - $\hat{y} = w \cdot x + b = 1 \cdot 1 + 0 = 1$
   - Sai số $e = \hat{y} - y = 1 - 3 = -2$
   - $L = e^2 = (-2)^2 = 4$
2. **Backward (Chain Rule):**
   - $\frac{\partial L}{\partial e} = 2e = 2(-2) = -4$
   - $\frac{\partial L}{\partial w} = \frac{\partial L}{\partial e} \cdot \frac{\partial e}{\partial w} = (-4) \cdot x = (-4) \cdot 1 = \mathbf{-4}$
   - $\frac{\partial L}{\partial b} = \frac{\partial L}{\partial e} \cdot \frac{\partial e}{\partial b} = (-4) \cdot 1 = \mathbf{-4}$

**Phân vai sống còn:** `loss.backward()` **CHỈ tính và ghi gradient vào `.grad`** — nó **KHÔNG tự sửa trọng số** (`w = w - lr * grad`). Việc cập nhật trọng số là nhiệm vụ riêng của `optimizer.step()`.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để đối chiếu đạo hàm giải tích với kiểm chứng đạo hàm số (finite difference):

```python
x, y, w, b = 1.0, 3.0, 1.0, 0.0

# 1. Forward
y_hat = w * x + b
err = y_hat - y
loss = err ** 2

# 2. Backward bằng quy tắc dây chuyền
dL_de = 2.0 * err
grad_w = dL_de * x
grad_b = dL_de * 1.0

# 3. Kiểm chứng nhanh bằng đạo hàm số (eps = 1e-6)
eps = 1e-6
num_grad_w = (((w + eps) * x + b - y) ** 2 - loss) / eps
num_grad_b = ((w * x + (b + eps) - y) ** 2 - loss) / eps

print(f"Forward: y_hat={y_hat}, loss={loss}")
print(f"Backward tay:  grad_w={grad_w:.4f}, grad_b={grad_b:.4f}")
print(f"Kiểm chứng số: grad_w={num_grad_w:.4f}, grad_b={num_grad_b:.4f}")
```

## 4. Liên hệ thực tế với các Repo AI

- Khi fine-tune mô hình lớn (CNN, YOLO hay LLM với LoRA), bộ nhớ VRAM tốn nhiều nhất lúc huấn luyện chính là để **lưu lại kết quả trung gian của bước Forward** phục vụ cho bước Backward. Đó là lý do lúc suy luận (API thật) ta luôn bật `torch.inference_mode()` để không lưu đồ thị này và tiết kiệm hơn nửa bộ nhớ!

## 5. Lỗi hay gặp ngoài thực tế

- **Gọi `loss.backward()` rồi tưởng `w` đã được cập nhật:** Nếu quên `optimizer.step()`, loss sẽ đứng yên mãi mãi qua 100 epoch!

## 6. Tự kiểm tra

**03.01A.** Với x=1,y=3,w=1,b=0 và L=(w*x+b−y)^2, tính gradient w và b.

**03.01B.** loss.backward có tự thực hiện bước trừ learning_rate*gradient không?

---

**Đáp án ngắn:**

- **03.01A:** `grad_w = -4` và `grad_b = -4` (vì $e = 1 \cdot 1 + 0 - 3 = -2$, nên $2e \cdot x = -4$ và $2e = -4$).
- **03.01B:** **Không.** `loss.backward()` chỉ tính gradient và lưu vào `.grad`; bước cập nhật `w = w - lr * grad` do `optimizer.step()` thực hiện.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/05-dataset-and-dataloader.md) · [Bài tiếp](../../03-autograd-and-training/lessons/02-autograd-and-gradients.md)
