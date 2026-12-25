# Bài 06.02 — Đóng băng backbone, chỉ học head

## 1. Linear Probing (Đóng băng Backbone) hoạt động thế nào?

Khi dữ liệu mới ít (vài trăm đến vài nghìn ảnh), chiến lược an toàn và nhanh nhất bước đầu là **đóng băng toàn bộ backbone pretrained**, chỉ cho phép huấn luyện lớp `fc` (head) cuối cùng.

> **Thử chuyển đổi trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Transfer & Freeze**, so sánh giữa **Đóng băng Backbone** (`0.05%` tham số học = `5,130` tham số) với **Train toàn bộ** (`100%` = hơn 11 triệu tham số), và thử bật ô cảnh báo **Quên đặt `backbone.eval()`**!

### Đếm nhanh tham số của Head `Linear(512, 10)` (có bias)

$$\text{Params}_{\text{head}} = 512 \times 10 + 10 = 5{,}120 + 10 = \mathbf{5{,}130} \text{ tham so}$$

So với ~11.18 triệu tham số của cả ResNet18, bạn chỉ phải cập nhật chưa tới **0.05%** tổng số tham số → train cực nhanh trên CPU và rất khó overfit!

## 2. Hai bước BẮT BUỘC để đóng băng Backbone thật sự sạch

Nhiều lập trình viên chỉ viết vòng lặp tắt `requires_grad`:

```python
# Mới chỉ khóa được WEIGHTS (parameters), CHƯA khóa được BUFFERS của BatchNorm!
# for p in model.parameters():
#     p.requires_grad = False
```

**Cạm bẫy quan trọng (đã học ở Bài 04.01):** Trong ResNet có hàng chục lớp `BatchNorm2d`. Các giá trị `running_mean` và `running_var` là **buffer** (không phải parameter!). Nếu bạn chỉ tắt `requires_grad` mà vẫn để `model.train()` suốt vòng học head, các buffer thống kê ImageNet quý giá trong backbone sẽ **bị ghi đè theo từng batch nhỏ dữ liệu mới!**

**Checklist đóng băng chuẩn 3 bước:**
1. Đặt `p.requires_grad = False` cho toàn bộ backbone.
2. Thay head mới (`model.fc = nn.Linear(512, 10)`) và chỉ truyền `model.fc.parameters()` vào `optimizer`.
3. Giữ các khối backbone ở chế độ **`.eval()`** (hoặc đặt các lớp `BatchNorm2d` của backbone ở `.eval()`) trong lúc train head.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để đối chiếu số tham số trainable vs frozen trong chiến lược đóng băng backbone ResNet18:

```python
backbone_params = 9_536 + 147_968 + 525_568 + 2_099_712 + 8_393_728
head_in, head_out = 512, 10
head_params = head_in * head_out + head_out  # weight + bias

total = backbone_params + head_params
print(f"Tham số Head Linear({head_in}, {head_out}) có bias: {head_params:,}")
print(f"Tham số Backbone đóng băng:                 {backbone_params:,}")
print(f"Tỷ lệ tham số cần học (Linear Probing):     {head_params / total:.4%}")
```

## 4. Lỗi hay gặp ngoài thực tế

- **Khởi tạo optimizer trên toàn bộ `model.parameters()` mà quên lọc `p.requires_grad`:** Dù `requires_grad=False` không sinh gradient, việc truyền thừa tham số vào `AdamW` (đặc biệt khi có `weight_decay`) có thể gây hành vi ngoài ý muốn hoặc tốn bộ nhớ quản lý không cần thiết. Luôn viết: `optimizer = Adam([p for p in model.parameters() if p.requires_grad], lr=1e-3)`.

## 5. Tự kiểm tra

**06.02A.** Head Linear(512,10) có bias có bao nhiêu tham số?

**06.02B.** Chỉ tắt requires_grad backbone có đủ để chắc mọi buffer của nó không đổi không?

---

**Đáp án ngắn:**

- **06.02A:** $512 \times 10 + 10 = \mathbf{5{,}130}$ tham số.
- **06.02B:** **Không.** Tắt `requires_grad` chỉ ngăn cập nhật parameter qua optimizer; các buffer như `running_mean` và `running_var` của `BatchNorm` vẫn thay đổi trong bước forward nếu backbone còn ở chế độ `train()`. Cần đặt backbone (hoặc các lớp BatchNorm của nó) về `.eval()`.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/01-pretrained-and-transfer.md) · [Bài tiếp](../../06-transfer-learning/lessons/03-pretrained-preprocessing.md)
