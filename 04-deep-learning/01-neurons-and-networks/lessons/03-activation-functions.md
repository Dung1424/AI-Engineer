# Bài 01.03 — Activation: vì sao cần ReLU, sigmoid hoặc tanh

## Ba phép biến đổi thường gặp

ReLU(z)=max(0,z): [−2,0,3] thành [0,0,3]. Sigmoid(z)=1/(1+exp(−z)): z=0 cho 0.5; z=2 cho khoảng 0.881. Tanh(z) đưa giá trị vào khoảng (−1,1), tanh(0)=0. Các đầu ra này phục vụ vai trò khác nhau; không chọn chỉ vì tên quen.

![Ba activation trên cùng khoảng giá trị đầu vào](../../figures/activation-functions.png)

Đường cong cho thấy vùng âm của ReLU bằng 0, còn sigmoid/tanh tiến gần giới hạn ở hai đầu. Đọc cả giá trị và độ dốc khi nối với gradient ở phần 03.

Giữa các lớp ẩn, ReLU tạo phi tuyến đơn giản. Ở bài toán nhị phân dùng một logit, sigmoid có thể biến logit thành xác suất ước lượng khi phục vụ. Với nhiều lớp loại trừ nhau, softmax trên trục lớp biến cả vector logits thành phân bố; nó không phải chỉ áp sigmoid độc lập cho từng phần tử.

## Dấu gradient và vùng bão hòa

Với z>0, đạo hàm ReLU bằng 1; z<0 bằng 0. Tại đúng 0, PyTorch dùng quy ước gradient 0 cho ReLU. Một neuron luôn ở vùng âm có thể không nhận gradient qua nhánh đó. Sigmoid/tanh ở vùng bão hòa có đạo hàm nhỏ; nhân nhiều đạo hàm nhỏ qua các lớp có thể làm gradient suy yếu.

Điều này không có nghĩa ReLU luôn tốt hoặc sigmoid bị cấm. Hãy phân biệt activation trong lớp ẩn với biến đổi đầu ra và loss đi kèm. `BCEWithLogitsLoss` nhận logit trực tiếp; không sigmoid trước rồi đưa vào nó. `CrossEntropyLoss` của project cũng nhận logits trực tiếp.

## Áp dụng

Khi xây mạng, ghi rõ shape và ý nghĩa đầu ra từng lớp. Đầu ra hồi quy không bị ràng buộc thường dùng lớp cuối tuyến tính. Không ép mọi kết quả dự báo số qua sigmoid vì sẽ giới hạn khoảng giá trị.

## Tự làm

**01.03A.** ReLU của [-4,1,5] là gì?

**01.03B.** Vì sao không đặt sigmoid trước BCEWithLogitsLoss?

[Lời giải theo mã 01.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn activation theo vai trò và không nhầm logit với probability.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/02-one-neuron.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/04-layers-and-parameter-counts.md)
