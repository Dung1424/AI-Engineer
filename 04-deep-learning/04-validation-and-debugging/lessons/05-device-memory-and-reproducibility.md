# Bài 04.05 — CPU, MPS, bộ nhớ và tái lập kết quả

## Chạy đúng trước khi chạy nhanh

CPU đủ cho mạng và bộ chữ số nhỏ của chặng. Trên Mac M1, PyTorch có backend MPS nếu runtime/phần cứng hỗ trợ. Kiểm tra `torch.backends.mps.is_available()` rồi chuyển cả model và batch sang mps. CUDA là backend khác, không dùng nó cho GPU tích hợp của Mac.

Project mặc định CPU để có kết quả đối chiếu. `--device mps` là lựa chọn có chủ đích; nếu chưa sẵn sàng, chương trình báo để đổi lại CPU. Không khẳng định MPS luôn nhanh hơn ở model nhỏ, vì chi phí chuyển/điều phối có thể chiếm phần lớn.

## Bộ nhớ đến từ nhiều nơi

Weights, gradient, trạng thái optimizer và activation đều dùng bộ nhớ. Batch lớn làm activation tăng; giữ tensor loss còn graph trong list qua nhiều batch cũng có thể giữ bộ nhớ ngoài ý muốn. Ghi log bằng item và chỉ giữ những gì cần.

Giảm batch_size hoặc kích thước ảnh có thể giảm bộ nhớ nhưng thay đổi lượng step hoặc bài toán. Không xử lý lỗi bộ nhớ bằng cách xóa ngẫu nhiên tensor đang cần cho backward. Mixed precision/accumulation là phần mở rộng sau khi đã hiểu loop cơ bản.

## Seed là điều kiện cần trong một phép so

Project cố định seed Python/NumPy/PyTorch và generator DataLoader, ghi phiên bản, device, split và hash dữ liệu. Cùng seed không bảo đảm mọi backend/phiên bản cho số giống từng bit; một số phép tính có tính không xác định hoặc sai khác số thực.

Nếu đổi CPU sang MPS, kiểm tra lại chất lượng và thời gian thay vì chỉ xem code chạy. Artifact inference được lưu CPU để việc nạp trên CPU rõ ràng; chính sách device phục vụ tách khỏi lựa chọn train.

## Tự làm

**04.05A.** Trên Mac M1 có nên đặt device=cuda chỉ vì muốn dùng GPU không?

**04.05B.** Cùng seed nhưng khác backend/phiên bản có chắc kết quả giống từng bit không?

[Lời giải theo mã 04.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn device hợp lệ và ghi đủ điều kiện của một lần chạy.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/04-regularization-and-learning-rate.md) · [Bài tiếp](../../05-images-and-cnn/lessons/01-image-to-tensor.md)
