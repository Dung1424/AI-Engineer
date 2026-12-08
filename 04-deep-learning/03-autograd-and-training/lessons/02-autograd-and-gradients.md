# Bài 03.02 — Autograd: để PyTorch tính gradient

## Viết lại ví dụ bằng tensor

Tạo w=torch.tensor(1.,requires_grad=True), b tương tự bằng 0. Tính prediction=w*2+b, loss=(prediction−5)**2 rồi loss.backward(). Sau đó w.grad gần −12 và b.grad gần −6. Autograd theo dõi các phép tính forward để tính đạo hàm, không cần bạn viết lại từng đạo hàm của mạng lớn.

Parameter của nn.Module mặc định được thiết kế để học gradient. Target class-index kiểu long không cần requires_grad. Theo dõi mọi pixel/nhãn không giúp model học tốt hơn mà có thể tăng chi phí hoặc sai mục đích.

## Gradient được tích lũy

Gọi backward thêm một lượt trên một đồ thị forward mới mà chưa xóa grad sẽ cộng đóng góp vào grad cũ. Với cùng phép tính và tham số chưa đổi, grad w có thể từ −12 thành −24. PyTorch hỗ trợ cơ chế này để gradient accumulation có chủ đích; với loop cơ bản, phải zero_grad trước mỗi lượt cập nhật.

Một đồ thị thường được giải phóng sau backward. Gọi backward lại trên đúng đồ thị đó có thể lỗi nếu phần trung gian đã giải phóng. Không chữa mọi lỗi bằng retain_graph=True; hãy xác định bạn có cần một forward mới hay thật sự cần giữ graph.

## Những cách làm đứt graph

`.item()` đưa scalar ra số Python, `.detach()` tách tensor khỏi graph. Dùng để ghi log hoặc suy luận có chủ đích, không chèn vào đường tính loss cần gradient. Đừng chuyển loss thành float rồi mong `.backward()` còn hoạt động.

Quan sát grad=None giúp đặt câu hỏi: tham số có được dùng trong forward không, có requires_grad không, hoặc có nhánh detach không? None khác một gradient số 0 được tính ra.

## Tự làm

**03.02A.** Hai backward trên hai forward giống nhau, chưa đổi w và chưa zero grad: −12 cộng −12 thành gì?

**03.02B.** Vì sao không gọi loss.item() rồi dùng số đó để backward?

[Lời giải theo mã 03.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đối chiếu autograd với tính tay và nhận ra tích lũy/đứt graph.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/01-chain-rule-by-hand.md) · [Bài tiếp](../../03-autograd-and-training/lessons/03-optimizer-and-training-step.md)
