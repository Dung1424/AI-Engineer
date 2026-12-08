# Bài 02.05 — Dataset, DataLoader và mini-batch

## Tách một mẫu và một lô mẫu

Dataset trả `(features,target)` cho một chỉ số. DataLoader gom nhiều mẫu thành batch, có thể shuffle và điều phối cách đọc. Một ảnh [1,32,32] cùng nhãn scalar trở thành batch [64,1,32,32] và nhãn [64].

Nếu có 130 mẫu, batch_size=64, drop_last=False thì một epoch có 3 batch: 64,64,2. Với một optimizer.step mỗi batch, đó là 3 lần cập nhật mỗi epoch. “Epoch 10” không có nghĩa chỉ cập nhật 10 lần.

## Shuffle có vai trò gì

Shuffle train giúp giảm phụ thuộc thứ tự mẫu trong các cập nhật mini-batch. Validation/test thường không cần shuffle để dễ truy chỉ số; metric đúng cách không phụ thuộc thứ tự mẫu. Shuffle không làm dữ liệu trùng nhóm hoặc ảnh biến thể thoát leakage giữa các tập.

Chia tập trước khi augmentation. Nếu một ảnh gốc có nhiều bản crop/rotate, chúng phải được quản lý cùng vai trò dữ liệu phù hợp. Không nhân ảnh lên rồi split ngẫu nhiên các bản gần giống sang cả train/test.

## Lựa chọn trên máy cá nhân

Project dùng num_workers=0 để bắt đầu ổn định trên macOS. Tăng worker không luôn nhanh hơn, nhất là dataset nhỏ. Khi bật nhiều process, cần hiểu điểm vào `if __name__ == '__main__'` và chi phí khởi động/chép dữ liệu.

Seed cho generator giúp tái tạo thứ tự shuffle trong môi trường đã nêu. Muốn tái tạo toàn bộ buổi train còn phụ thuộc model, optimizer, backend và trạng thái random khác.

## Tự làm

**02.05A.** Có 130 mẫu, batch 64, không drop_last: 2 epoch có bao nhiêu optimizer step nếu mỗi batch một step?

**02.05B.** Có nên tạo 5 bản biến thể của ảnh rồi chia ngẫu nhiên tất cả các bản sang train/test không?

[Lời giải theo mã 02.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt sample/batch/epoch/step và đặt Dataset/DataLoader đúng chỗ.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/04-module-and-batches.md) · [Bài tiếp](../../03-autograd-and-training/lessons/01-chain-rule-by-hand.md)
