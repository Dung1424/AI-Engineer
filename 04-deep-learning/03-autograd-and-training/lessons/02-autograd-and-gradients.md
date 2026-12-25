# Bài 03.02 — Autograd: để PyTorch tính gradient

## 1. Đồ thị tính toán động (Computation Graph) là gì?

Bạn không cần viết tay đạo hàm cho mạng 50 lớp. Khi một tensor có `requires_grad=True`, PyTorch **âm thầm ghi lại mọi phép toán** đi qua nó thành một đồ thị tính toán. Khi gọi `loss.backward()`, động cơ **Autograd** duyệt ngược đồ thị đó và điền kết quả vào `.grad` của từng tham số.

Hai đặc tính quan trọng nhất của Autograd mà mọi kỹ sư phải thuộc lòng:

### 1) PyTorch MẶC ĐỊNH cộng dồn `.grad` (Gradient Accumulation)

Nếu bạn chạy `backward()` lần 1 được `w.grad = -12`, rồi **quên gọi `zero_grad()`** và chạy `backward()` lần 2 trên cùng phép tính (cũng ra `-12`):

$$-12 + (-12) = \mathbf{-24}$$

Tại sao PyTorch thiết kế "kỳ lạ" như vậy? Vì khi GPU nhỏ không chứa nổi batch 64, kỹ sư cố tình cộng dồn gradient qua 4 micro-batch cỡ 16 rồi mới gọi `optimizer.step()` và `zero_grad()` một lần! Nhưng trong vòng huấn luyện thông thường, quên `zero_grad()` sẽ làm gradient phình to và phá hỏng quá trình học.

> **Thử tận mắt ở Phòng thí nghiệm Deep Learning bên trên:** mở tab **Autograd & 1 Step**, bật ô **Quên `optimizer.zero_grad()`** rồi bấm **Chạy 1 Step** vài lần — bạn sẽ thấy Loss nhảy vọt và dao động hỗn loạn ngay lập tức!

### 2) Tại sao KHÔNG gọi `loss.item()` rồi dùng số đó để `backward()`?

`loss.item()` rút ra một **số `float` Python thuần túy** — hoàn toàn **cắt đứt khỏi đồ thị tính toán** của PyTorch! Số `float` Python không có `grad_fn`, không nhớ phép tính nào đã tạo ra nó, nên **không thể gọi `.backward()`**. `loss.item()` chỉ dùng để in log hoặc cộng tổng thống kê loss (giúp tránh giữ cả đồ thị trong RAM gây rò rỉ bộ nhớ!).

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng rõ hai cơ chế: cộng dồn gradient khi quên reset vs xóa gradient đúng cách mỗi bước:

```python
grad_w = 0.0

# Giả lập 2 lần backward cùng ra gradient = -12 mà QUÊN zero_grad()
for step in [1, 2]:
    grad_this_step = -12.0
    grad_w += grad_this_step  # PyTorch luôn += vào .grad
    print(f"Lần backward #{step} (quên zero_grad): w.grad = {grad_w}")

# Cách đúng: luôn reset về 0 trước mỗi bước mới
grad_w = 0.0
for step in [1, 2]:
    grad_w = 0.0  # tương đương optimizer.zero_grad(set_to_none=True)
    grad_w += -12.0
    print(f"Lần backward #{step} (có zero_grad):   w.grad = {grad_w}")
```

## 3. Lỗi hay gặp ngoài thực tế

- **Rò rỉ bộ nhớ (OOM) vì cộng thẳng tensor `loss` vào biến lịch sử:** Viết `total_loss += loss` thay vì `total_loss += loss.item()` sẽ giữ nguyên toàn bộ đồ thị tính toán của mọi batch trong RAM cho tới khi tràn bộ nhớ!
- **Gọi `loss.backward()` khi `loss` không phải 1 số vô hướng (scalar):** `backward()` chỉ gọi trực tiếp trên 1 số duy nhất (như mean loss); nếu `loss` là vector 16 phần tử phải lấy `.mean()` trước.

## 4. Tự kiểm tra

**03.02A.** Hai backward trên hai forward giống nhau, chưa đổi w và chưa zero grad: −12 cộng −12 thành gì?

**03.02B.** Vì sao không gọi loss.item() rồi dùng số đó để backward?

---

**Đáp án ngắn:**

- **03.02A:** Thành **`-24`** vì Autograd mặc định cộng dồn (`+=`) gradient vào `.grad` nếu chưa gọi `zero_grad()`.
- **03.02B:** Vì `loss.item()` trả về một số `float` Python thuần đã tách rời hoàn toàn khỏi đồ thị tính toán (computation graph) của PyTorch, không còn thông tin để truy ngược đạo hàm.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/01-chain-rule-by-hand.md) · [Bài tiếp](../../03-autograd-and-training/lessons/03-optimizer-and-training-step.md)
