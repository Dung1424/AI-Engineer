# Bài 04.05 — CPU, MPS, bộ nhớ và tái lập kết quả

## 1. Chọn đúng `device` theo phần cứng thực tế

PyTorch hỗ trợ 3 đích chạy phổ biến, và bạn **không bao giờ nên hardcode `device="cuda"`**:

| Phần cứng máy | Tên `device` hợp lệ trong PyTorch | Ghi chú thực tế |
| --- | --- | --- |
| Máy tính thường / Server không GPU | `"cpu"` | Luôn chạy được, rất đủ cho project ảnh nhỏ 8×8 (`TinyCNN`) |
| GPU NVIDIA (Linux / Windows) | `"cuda"` | Kiểm tra trước bằng `torch.cuda.is_available()` |
| **Mac Apple Silicon (M1/M2/M3/M4)** | **`"mps"`** (*Metal Performance Shaders*) | **KHÔNG có CUDA!** Đặt `device="cuda"` trên Mac M1 sẽ báo lỗi ngay lập tức |

Mẫu hàm chọn thiết bị an toàn chuẩn công nghiệp:

```python
def select_device_label(has_cuda: bool, has_mps: bool) -> str:
    if has_cuda:
        return "cuda"
    if has_mps:
        return "mps"
    return "cpu"


print("Máy Linux có GPU NVIDIA:", select_device_label(has_cuda=True, has_mps=False))
print("Máy Mac Apple Silicon:  ", select_device_label(has_cuda=False, has_mps=True))
print("Server CPU tiêu chuẩn:  ", select_device_label(has_cuda=False, has_mps=False))
```

## 2. Đặt Seed và giới hạn thật sự của Tái lập (Reproducibility)

Khi thử nghiệm nghiêm túc, ta luôn khóa seed cho cả `random`, `numpy`, và `torch` (ví dụ `seed = 42`) để kết quả ổn định trên cùng một máy và cùng môi trường.

**Tuy nhiên, cần hiểu một sự thật kỹ thuật quan trọng:**

> Ngay cả khi đặt **cùng một `seed = 42`**, nếu bạn chạy trên **khác phần cứng/backend** (`cpu` vs `mps` vs `cuda`) hoặc **khác phiên bản PyTorch / cuDNN**, kết quả **KHÔNG chắc chắn giống nhau từng bit!**

Lý do: phép cộng dấu phẩy động trên GPU song song không hoàn toàn giao hoán ($(a+b)+c$ có thể lệch ở chữ số thập phân thứ 7 so với $a+(b+c)$), và mỗi backend dùng nhân tính toán (kernel) khác nhau. Vì vậy:
- Khi viết test tự động (CI), hãy kiểm tra theo **ngưỡng sai số dung sai (`atol/rtol`)** hoặc khóa môi trường, thay vì kỳ vọng hai máy khác nhau khớp từng bit!
- Luôn lưu kèm phiên bản thư viện và `device` vào báo cáo thí nghiệm.

## 3. Ba nguyên nhân chính gây hết bộ nhớ (OOM)

1. **`batch_size` quá lớn** (activation tăng tuyến tính theo `N`) → giảm `batch_size` xuống một nửa.
2. **Quên `torch.inference_mode()` khi đánh giá Validation / Test** → đồ thị tính toán phình đầy bộ nhớ vô ích.
3. **Cộng thẳng tensor `loss` vào biến tổng thay vì `loss.item()`** → giữ trọn chuỗi đồ thị của mọi batch suốt epoch.

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Chạy mượt trực tiếp trên Mac Apple Silicon nhờ tự động chọn backend phù hợp (ONNX Runtime CPU/CoreML, PyTorch MPS/CPU cho YOLO11s-Pose) mà không bao giờ ép cứng `cuda`.

## 5. Tự kiểm tra

**04.05A.** Trên Mac M1 có nên đặt device=cuda chỉ vì muốn dùng GPU không?

**04.05B.** Cùng seed nhưng khác backend/phiên bản có chắc kết quả giống từng bit không?

---

**Đáp án ngắn:**

- **04.05A:** **Không.** Mac M1 không dùng GPU NVIDIA nên không có CUDA; đặt `device="cuda"` sẽ gây lỗi. Muốn dùng GPU trên Mac Apple Silicon phải kiểm tra `torch.backends.mps.is_available()` và chọn `"mps"` (hoặc `"cpu"` nếu cần độ tương thích cao nhất).
- **04.05B:** **Không.** Khác phần cứng/backend (`cpu`/`mps`/`cuda`) hoặc khác phiên bản PyTorch/thư viện toán học có thể thay đổi thứ tự cộng dấu phẩy động và kernel thực thi, nên chỉ đảm bảo ổn định về xu hướng/metric chứ không cam kết giống từng bit.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/04-regularization-and-learning-rate.md) · [Bài tiếp](../../05-images-and-cnn/lessons/01-image-to-tensor.md)
