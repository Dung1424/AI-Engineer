# Bài 06.04 — Fine-tuning: mở học thêm các lớp có chủ đích

## 1. Khi nào cần đi từ Đóng băng Backbone sang Fine-tuning?

Nếu chỉ đóng băng backbone và học `fc` (head), mô hình dùng nguyên bộ đặc trưng ImageNet để phân loại. Khi ảnh bài toán mới **khác nhiều so với ảnh đời thường ImageNet** (ví dụ: ảnh X-quang y tế, ảnh mạch điện tử, ảnh camera nhiệt) và bạn có lượng dữ liệu đủ lớn, hãy thực hiện **Fine-tuning 2 giai đoạn**:

```mermaid
flowchart LR
    G1["Giai đoạn 1 (Warm-up Head)<br/>Đóng băng Backbone · Học mỗi Head<br/>(lr = 1e-3, vài epoch)"] --> G2["Giai đoạn 2 (Unfreeze có chủ đích)<br/>Mở khóa Layer 4 + Head<br/>Tạo lại Optimizer với lr nhỏ (1e-4)"]
```

Tại sao phải warm-up head trước rồi mới mở `layer4` với **`lr` nhỏ hơn 10 lần**?
- Nếu mở `layer4` ngay lúc head còn trọng số ngẫu nhiên, gradient khổng lồ từ head sẽ truyền ngược vào và **phá nát bộ trọng số pretrained quý giá** (*catastrophic forgetting*).

> **Thử ngay ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Transfer & Freeze** rồi chuyển sang **Fine-tune Layer 4 + Head** để xem tỷ lệ tham số học và gợi ý `lr` phân tầng (`1e-4` cho Layer 4, `1e-3` cho Head).

## 2. Hai cái bẫy chí mạng khi Unfreeze

### Bẫy 1: Bật `requires_grad = True` cho `layer4` nhưng QUÊN thêm nó vào `optimizer`!

Nếu lúc đầu bạn tạo `optimizer = Adam(model.fc.parameters(), lr=1e-3)`, rồi sau đó bạn bật `p.requires_grad = True` cho `model.layer4` **nhưng KHÔNG tạo lại optimizer (hoặc gọi `optimizer.add_param_group(...)`)**:

- `layer4` có tính gradient trong `.grad`,
- **NHƯNG `optimizer.step()` CHỈ duyệt đúng danh sách `model.fc` mà nó giữ từ đầu** → **`layer4` KHÔNG HỀ được cập nhật một ly nào!**

### Bẫy 2: Thử head-only rồi fine-tune, chấm `Test` mỗi lượt và chọn số cao nhất

Giống hệt Chặng 3: so sánh giữa *head-only*, *unfreeze layer4*, và *unfreeze toàn bộ* là **quá trình chọn mô hình (model selection)** — bắt buộc phải chấm và chọn trên **`Validation`**, **tuyệt đối KHÔNG chấm trên `Test` mỗi lượt rồi nhặt con số cao nhất!**

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây kiểm chứng lỗi quên đưa `layer4` vào optimizer và cho thấy cách viết `param_groups` với learning rate khác nhau cho `layer4` và `fc`:

```python
# Mô phỏng danh sách tham số trong 2 lớp
params = {
    "layer4": {"value": 1.0, "requires_grad": True, "grad": 0.5},
    "fc": {"value": 1.0, "requires_grad": True, "grad": 0.5},
}

# BẪY: Optimizer chỉ nắm danh sách ["fc"] dù layer4 đã bật requires_grad=True
optimizer_wrong_list = ["fc"]
for name in optimizer_wrong_list:
    params[name]["value"] -= 0.1 * params[name]["grad"]
print("Sau step với optimizer chỉ giữ fc -> layer4:", params["layer4"]["value"], "| fc:", params["fc"]["value"])

# CÁCH ĐÚNG: Optimizer chứa đủ param_groups với LR phân tầng
param_groups = [
    {"names": ["layer4"], "lr": 1e-4},
    {"names": ["fc"], "lr": 1e-3},
]
for group in param_groups:
    for name in group["names"]:
        if params[name]["requires_grad"]:
            params[name]["value"] -= group["lr"] * params[name]["grad"]
print("Sau step với param_groups đúng    -> layer4:", round(params["layer4"]["value"], 6), "| fc:", round(params["fc"]["value"], 6))
```

## 4. Tự kiểm tra

**06.04A.** Bật requires_grad cho layer4 nhưng optimizer chỉ chứa fc thì layer4 có được optimizer cập nhật không?

**06.04B.** Có nên tune head-only/fine-tune bằng cách chấm test mỗi lượt rồi chọn số cao nhất không?

---

**Đáp án ngắn:**

- **06.04A:** **Không.** `optimizer.step()` chỉ cập nhật các tham số đã được đăng ký trong `param_groups` của nó; sau khi mở khóa `layer4` phải tạo lại optimizer hoặc thêm nhóm tham số mới cho `layer4`.
- **06.04B:** **Không.** Việc so sánh và chọn giữa các cấu hình head-only/fine-tune phải làm trên tập `validation`; chấm `test` mỗi lượt rồi chọn số cao nhất làm tập test mất tính độc lập.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/03-pretrained-preprocessing.md) · [Bài tiếp](../../06-transfer-learning/lessons/05-design-a-transfer-experiment.md)
