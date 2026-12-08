# Bài 01.04 — Ghép lớp và đếm tham số của một mạng

## Theo một mẫu qua hai lớp

Đầu vào [1,2]. Lớp ẩn thứ nhất có hai neuron: h1=ReLU(1*1+2*0+0)=1, h2=ReLU(1*0+2*1−1)=1. Lớp ra tính z=2*h1−h2+0.5=1.5. Đây là forward: áp các phép tính từ đầu vào tới đầu ra, chưa cập nhật gì.

Một lớp fully connected nhận d đầu vào, tạo h đầu ra có d*h trọng số và h bias. Với Linear(2,3): 2*3+3=9. Linear(3,1) có 3*1+1=4. Mạng 2→3→1 có tổng 13 tham số nếu cả hai lớp có bias; ReLU không thêm tham số.

## Batch không nhân số tham số

Cho 8 mẫu vào mạng trên, shape lần lượt [8,2]→[8,3]→[8,1]. Cả 8 mẫu dùng cùng 13 tham số. Batch lớn tăng số phép tính và bộ nhớ trung gian, không tạo thêm một mạng riêng cho từng mẫu.

Trong PyTorch, Linear lưu weight theo [out_features,in_features], dù khi viết toán bạn có thể dùng quy ước vector cột khác. Với input [batch,in], thư viện tính tương đương input @ weight.T + bias. Đừng sửa tensor bằng reshape chỉ để che lỗi mà chưa xác định hàng/cột có ý nghĩa gì.

## Áp dụng

Đếm tham số và ghi shape trước khi chạy giúp nhận ra đầu ra quá lớn hoặc Flatten sai chỗ. Mạng nhiều tham số hơn có thể biểu diễn linh hoạt hơn nhưng cũng tốn tài nguyên và dễ khớp nhiễu. Chọn độ sâu/rộng bằng thử nghiệm có kiểm chứng.

## Tự làm

**01.04A.** Đếm tham số mạng Linear(4,3)→ReLU→Linear(3,2), đều có bias.

**01.04B.** Batch 16 thay batch 8 có làm số tham số mạng tăng gấp đôi không?

[Lời giải theo mã 01.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được shape qua từng lớp và tự đếm weights/bias.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/03-activation-functions.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/05-outputs-and-loss.md)
