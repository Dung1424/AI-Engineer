# Bài 05.03 — Padding, stride và pooling đổi shape ra sao

## 1. Một công thức tính Shape đầu ra dùng cho MỌI lớp `Conv2d`

Mỗi khi thiết kế hoặc debug CNN, bạn cần biết chính xác kích thước không gian $(H_{\text{out}}, W_{\text{out}})$ sau từng lớp để nối khớp vào lớp `Linear` cuối cùng mà không bị crash.

Với đầu vào kích thước $H_{\text{in}}$, kernel $K$, padding $P$, stride $S$ và dilation $D$ (mặc định $D = 1$):

$$H_{\text{out}} = \left\lfloor \frac{H_{\text{in}} + 2P - D(K - 1) - 1}{S} \right\rfloor + 1$$

Khi $D = 1$ (99% trường hợp thường gặp), công thức gọn thành:

$$H_{\text{out}} = \left\lfloor \frac{H_{\text{in}} + 2P - K}{S} \right\rfloor + 1$$

> **Thử bật tắt `Padding = 0 / 1` và `Stride = 1 / 2` ở Phòng thí nghiệm Deep Learning bên trên** (tab **Phép trượt Conv2D**) để thấy ngay kích thước lưới đầu ra co giãn đúng theo công thức này!

| Tham số | Vai trò trực giác | Ví dụ hay dùng |
| --- | --- | --- |
| **Padding (`P`)** | Bọc thêm viền số `0` quanh ảnh để giữ nguyên kích thước và không bỏ quên thông tin mép ảnh | `K=3, P=1, S=1` → **giữ nguyên $H, W$** |
| **Stride (`S`)** | Bước nhảy mỗi lần trượt kernel | `S=2` → giảm kích thước không gian gần một nửa |
| **MaxPool2d(2, 2)** | Lấy giá trị lớn nhất trong mỗi ô `2×2` (0 tham số học!) | Giảm `H, W` xuống còn một nửa, giữ nguyên số kênh `C` |

## 2. Hai phép tính mẫu bạn sẽ gặp thẳng trong project

1. **Input = 7, kernel = 3, stride = 2, padding = 0, dilation = 1:**
   $$H_{\text{out}} = \left\lfloor \frac{7 + 0 - 3}{2} \right\rfloor + 1 = \left\lfloor \frac{4}{2} \right\rfloor + 1 = 2 + 1 = \mathbf{3}$$
2. **Chuyển từ bản đồ đặc trưng CNN sang lớp `Linear` (`Flatten`):**
   Sau lớp pooling, tensor của project có shape `[N, 16, 8, 8]`. Khi gọi `torch.flatten(x, start_dim=1)` (giữ nguyên trục `0` là batch size `N`, trải phẳng các trục `1, 2, 3` thành một chiều duy nhất):
   $$16 \times 8 \times 8 = 1024 \implies \text{output shape} = \mathbf{[N, 1024]}$$

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự động kiểm tra shape đi qua chuỗi `Conv2d → MaxPool2d → Flatten`:

```python
def conv_out_size(h_in: int, kernel: int, stride: int = 1, padding: int = 0, dilation: int = 1) -> int:
    return (h_in + 2 * padding - dilation * (kernel - 1) - 1) // stride + 1


# 1. Kiểm chứng ví dụ: input=7, kernel=3, stride=2, padding=0, dilation=1
out_h = conv_out_size(h_in=7, kernel=3, stride=2, padding=0, dilation=1)
print(f"Input 7, K=3, S=2, P=0, D=1 -> Output = {out_h}")

# 2. Theo dõi shape qua TinyCNN với ảnh 16x16 và Flatten từ trục 1
N, C, H, W = 32, 16, 8, 8
flat_dim = C * H * W
print(f"Sau pooling [{N}, {C}, {H}, {W}] -> Flatten(start_dim=1) -> [{N}, {flat_dim}]")
```

## 4. Lỗi hay gặp ngoài thực tế

- **Gọi `torch.flatten(x)` mà quên `start_dim=1`:** Nó sẽ trải phẳng cả trục batch `N` thành một vector 1 chiều khổng lồ `[N * 1024]`, làm vỡ ngay lớp `nn.Linear` phía sau!
- **Đổi kích thước ảnh đầu vào nhưng quên sửa `in_features` của lớp `Linear` sau `Flatten`:** Khi ảnh đổi từ `8×8` sang `16×16`, số chiều sau `Flatten` tăng gấp 4 lần → nhiều kiến trúc hiện đại (như ResNet) dùng `AdaptiveAvgPool2d((1, 1))` ngay trước `Linear` để đầu ra luôn cố định `[N, C]` bất kể kích thước ảnh!

## 5. Tự kiểm tra

**05.03A.** Input 7, kernel 3, stride 2, padding 0, dilation 1 có output bao nhiêu?

**05.03B.** Sau pooling project có [N,16,8,8]; Flatten từ trục 1 tạo shape gì?

---

**Đáp án ngắn:**

- **05.03A:** $\lfloor (7 + 0 - 3) / 2 \rfloor + 1 = \mathbf{3}$.
- **05.03B:** Shape **`[N, 1024]`** (vì $16 \times 8 \times 8 = 1024$).

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/02-convolution-by-hand.md) · [Bài tiếp](../../05-images-and-cnn/lessons/04-build-a-small-cnn.md)
