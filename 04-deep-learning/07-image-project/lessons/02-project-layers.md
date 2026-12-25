# Bài 07.02 — Các module và hai luồng train/inference

## 1. Kiến trúc 2 luồng tách biệt nhưng CHUNG một nguồn sự thật

Giống như kiến trúc ML sạch ở Chặng 3, project `digit_dl` chia rõ làm hai thế giới riêng biệt nhưng **bắt buộc dùng chung đúng một module `preprocessing`**:

```mermaid
flowchart TD
    PRE["preprocessing.py<br/>(Nguồn sự thật duy nhất: resize, grayscale, normalize)"]
    subgraph TRAIN["Luồng Huấn Luyện Offline (digit-dl-train)"]
        DS["Dataset / DataLoader"] --> LOOP["Training Loop<br/>(zero_grad → forward → loss → backward → optimizer.step)"]
        LOOP --> CKPT["Lưu Artifact Bundle<br/>(state_dict + classes + config)"]
    end
    subgraph API["Luồng Phục Vụ Online (FastAPI)"]
        UP["Upload PNG/JPEG"] --> SVC["Inference Service<br/>(model.eval + inference_mode)"]
        SVC --> JSON["JSON: label + scores + version"]
    end
    PRE --> DS
    PRE --> SVC
    CKPT -.->|"Nạp 1 lần khi khởi động"| SVC
```

## 2. Hai quy tắc kiến trúc bất di bất dịch

1. **`optimizer.step()` CHỈ thuộc luồng Train — TUYỆT ĐỐI không xuất hiện trong API!**
   - Luồng API chỉ nạp trọng số đã chốt, bật `model.eval()` và `torch.inference_mode()` để suy luận nhanh, ổn định, không tự thay đổi trọng số khi nhận ảnh mới.
2. **Tại sao `Dataset` (lúc train) và `Service` (lúc API) PHẢI gọi chung một module `preprocessing`?**
   - Nếu lúc train bạn chia pixel cho `16.0` và chuẩn hóa `(x - 0.5) / 0.5`, nhưng sang API bạn lại tự viết lại công thức chia cho `255.0` và quên đảo màu nền → xảy ra **Training–Serving Skew (lệch tiền xử lý)**: model đạt `98%` offline nhưng trên API lại đoán sai gần hết!
   - Dùng chung **một hàm/module duy nhất** triệt tiêu hoàn toàn rủi ro viết lệch giữa hai nơi.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cách đóng gói một hàm `preprocess_digit_array` dùng chung giữa nhánh Offline (train) và nhánh Online (API):

```python
import numpy as np


def preprocess_digit_array(img_2d: np.ndarray, scale_max: float = 16.0) -> np.ndarray:
    """Nguồn sự thật duy nhất: đưa ảnh 2D [8, 8] -> tensor NCHW [1, 1, 8, 8] chuẩn hóa [-1, 1]."""
    arr = np.asarray(img_2d, dtype=np.float32)
    assert arr.shape == (8, 8), f"Kỳ vọng (8, 8), nhận được {arr.shape}"
    scaled = np.clip(arr / scale_max, 0.0, 1.0)
    normed = (scaled - 0.5) / 0.5
    return normed[None, None, :, :]


sample_8x8 = np.linspace(0, 16, 64).reshape(8, 8)
tensor_offline = preprocess_digit_array(sample_8x8)
tensor_online = preprocess_digit_array(sample_8x8)

print("Shape chuẩn hóa dùng chung:", tensor_offline.shape)
print("Khớp tuyệt đối offline vs online:", np.array_equal(tensor_offline, tensor_online))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Mọi cấu hình crop khuôn mặt (`pad_ratio`), thứ tự kênh màu (`RGB`), kích thước input và chuẩn hóa `mean/std` đều nằm trong một module tiền xử lý tập trung — nhờ vậy cả chế độ phân tích video offline lẫn chế độ Webcam WebSocket live đều cho kết quả cảm xúc và tuổi hoàn toàn nhất quán.

## 5. Tự kiểm tra

**07.02A.** optimizer.step thuộc luồng API hay train?

**07.02B.** Vì sao dùng cùng preprocessing module cho dataset và service?

---

**Đáp án ngắn:**

- **07.02A:** Thuộc **luồng Train** (tuyệt đối không dùng trong luồng API suy luận).
- **07.02B:** Để đảm bảo tính nhất quán tuyệt đối giữa dữ liệu lúc huấn luyện và lúc phục vụ, tránh lỗi lệch tiền xử lý (*training–serving skew*) làm giảm âm thầm độ chính xác trên API.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/01-task-and-data-contract.md) · [Bài tiếp](../../07-image-project/lessons/03-run-training.md)
