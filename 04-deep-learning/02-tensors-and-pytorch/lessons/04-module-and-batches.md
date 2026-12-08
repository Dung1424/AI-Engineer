# Bài 02.04 — nn.Module và forward của một mạng

## Module là nơi giữ cấu trúc và trạng thái

Một class kế thừa `nn.Module` gọi `super().__init__()`, tạo các lớp trong `__init__`, rồi mô tả cách nối chúng trong `forward`. Khi gọi `model(features)`, PyTorch chạy cơ chế của Module và forward; nên dùng cách gọi này thay vì gọi thẳng forward trong luồng bình thường.

Ví dụ `nn.Sequential(nn.Linear(2,3),nn.ReLU(),nn.Linear(3,2))` nhận [batch,2] và trả [batch,2]. Cấu trúc có thể ngắn bằng Sequential hoặc linh hoạt hơn bằng class; chọn theo việc cần hiểu/chỉnh, không theo số file nhiều hay ít.

```python
import torch
from torch import nn

class SmallNetwork(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(2, 3), nn.ReLU(), nn.Linear(3, 2))

    def forward(self, features):
        return self.layers(features)

model = SmallNetwork()
features = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
logits = model(features)
print("Shape đầu ra:", logits.shape)
```

Kết quả shape [2,2]: hai mẫu, mỗi mẫu hai logits. Tên `features`/`logits` nêu ý nghĩa; con số cụ thể thay đổi theo weights khởi tạo. Đoạn này chỉ kiểm tra forward, chưa có bước học.

## Tham số phải được đăng ký

Đặt các lớp vào thuộc tính Module hoặc ModuleList để framework quản lý. Một list Python chứa layer có thể không đăng ký như bạn tưởng. Nếu optimizer không thấy tham số, forward vẫn có thể chạy nhưng việc học/lưu/device không đúng ý.

Không tạo lại một lớp Linear ngẫu nhiên bên trong forward ở mỗi request: như vậy weights mới liên tục xuất hiện và không phải bộ đang được optimizer quản lý theo cấu trúc đã định.

## Luồng một batch

DataLoader đưa features và target. Model chỉ nhận features, trả logits. Hàm loss nhận logits và target. Optimizer nhìn parameters đã đăng ký để cập nhật sau backward. Nhãn không phải tham số của forward trừ khi thiết kế bài toán đặc biệt yêu cầu; ví dụ cơ bản này tách chúng rõ ràng.

Dùng số mẫu nhỏ để kiểm tra shape trước khi chạy nhiều epoch. Việc một batch chạy được là kiểm tra cấu trúc, còn việc model học và tổng quát hóa cần kiểm tra tiếp.

## Tự làm

**02.04A.** Vì sao không tạo nn.Linear mới trong forward mỗi lần gọi?

**02.04B.** Trong luồng cơ bản, target được đưa vào model hay vào loss?

[Lời giải theo mã 02.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết được Module nhỏ và truy được tham số nào được optimizer quản lý.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/03-matmul-and-linear.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/05-dataset-and-dataloader.md)
