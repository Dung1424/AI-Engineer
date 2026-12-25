# Bài 02.04 — nn.Module và forward của một mạng

## 1. Cấu trúc chuẩn của mọi mạng PyTorch (`nn.Module`)

Trong PyTorch, dù là mạng 2 lớp nhỏ hay một LLM hàng tỷ tham số, tất cả đều kế thừa từ `nn.Module` với đúng 2 phương thức cốt lõi:

```mermaid
flowchart LR
    INIT["__init__(self)<br/>Khai báo & đăng ký các lớp<br/>(nn.Linear, nn.Conv2d, ...)"] --> PARAMS["model.parameters()<br/>Optimizer nhìn thấy & cập nhật trọng số"]
    FWD["forward(self, x)<br/>Định nghĩa đường đi dữ liệu<br/>từ đầu vào x → logits"] --> LOSS["loss_fn(logits, target)<br/>Target đi vào LOSS, không đi vào model"]
```

Hai nguyên tắc vàng không được phá vỡ:

1. **Tất cả các lớp có tham số PHẢI được khai báo một lần trong `__init__`:**
   - Nếu bạn lỡ viết `nn.Linear(4, 3)(x)` ngay bên trong `forward()`, mỗi lần gọi `model(x)` nó sẽ **tạo mới một lớp với trọng số ngẫu nhiên hoàn toàn**, đồng thời `optimizer` **không hề biết** lớp đó tồn tại nên mạng vĩnh viễn không học được gì!
2. **Trong luồng cơ bản, `model(x)` chỉ nhận đầu vào `x` và trả về `logits`; còn `target` (nhãn) được đưa vào hàm `loss_fn(logits, target)`:**
   - Nhờ tách biệt này, khi đưa ra API phục vụ thực tế (lúc đó không có nhãn `target`), bạn vẫn gọi đúng một hàm `model(x)` mà không cần sửa kiến trúc.

## 2. Gọi `model(x)` thay vì `model.forward(x)`

Hãy luôn gọi `logits = model(x)`, **đừng** gọi trực tiếp `model.forward(x)`. Lý do: `model(x)` kích hoạt `__call__` của `nn.Module`, nơi PyTorch chạy đầy đủ các hook quan trọng (gradient hooks, profiling, phân tán đa GPU) trước và sau `forward()`.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa kiến trúc tách bạch giữa `__init__` (giữ trọng số bền vững) và `forward` (chỉ tính đường đi từ `x` tới `logits`):

```python
import numpy as np


class TinyMLP:
    """Mô phỏng tinh thần nn.Module: tạo tham số 1 lần ở __init__, chỉ tính ở forward."""

    def __init__(self, in_dim: int, hidden_dim: int, num_classes: int, seed: int = 42):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(scale=0.3, size=(in_dim, hidden_dim))
        self.b1 = np.zeros(hidden_dim)
        self.W2 = rng.normal(scale=0.3, size=(hidden_dim, num_classes))
        self.b2 = np.zeros(num_classes)

    def forward(self, x: np.ndarray) -> np.ndarray:
        h = np.maximum(0.0, x @ self.W1 + self.b1)
        return h @ self.W2 + self.b2  # trả logits thô

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return self.forward(x)


model = TinyMLP(in_dim=4, hidden_dim=8, num_classes=3)
batch_x = np.ones((2, 4))
logits_1 = model(batch_x)
logits_2 = model(batch_x)

print("Logits shape:", logits_1.shape)
print("Cùng đầu vào, 2 lần gọi khớp nhau 100%:", np.allclose(logits_1, logits_2))
```

## 4. Liên hệ thực tế với các Repo AI

- **Project chữ số cuối Chặng 4 (`TinyCNN`):** Toàn bộ `conv1`, `conv2`, `pool`, `fc` được đăng ký gọn trong `__init__`. Khi lưu checkpoint bằng `model.state_dict()`, PyTorch chỉ lưu những lớp đã được đăng ký là thuộc tính của `nn.Module` trong `__init__`.

## 5. Lỗi hay gặp ngoài thực tế

- **Lưu danh sách các lớp vào `list` Python thường (`self.layers = [nn.Linear(...), ...]`):** PyTorch không quét được `list` thường nên `model.parameters()` bị rỗng! Phải bọc bằng **`nn.ModuleList(...)`** hoặc **`nn.Sequential(...)`**.
- **Nhầm `super().__init__()`:** Quên gọi `super().__init__()` ở dòng đầu của `__init__` sẽ gây lỗi `AttributeError: cannot assign module before Module.__init__() call`.

## 6. Tự kiểm tra

**02.04A.** Vì sao không tạo nn.Linear mới trong forward mỗi lần gọi?

**02.04B.** Trong luồng cơ bản, target được đưa vào model hay vào loss?

---

**Đáp án ngắn:**

- **02.04A:** Vì mỗi lần gọi `forward` sẽ tạo ra trọng số ngẫu nhiên mới toanh, xóa sạch mọi thứ vừa học và `optimizer` không đăng ký/cập nhật được các tham số đó.
- **02.04B:** `target` được đưa vào **hàm `loss`** (`loss_fn(logits, target)`), còn `model` chỉ nhận đầu vào `x` và xuất ra dự đoán/`logits`.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/03-matmul-and-linear.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/05-dataset-and-dataloader.md)
