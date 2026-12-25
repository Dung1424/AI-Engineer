# Bài 08.01 — Từ upload ảnh tới kết quả API

## 1. Hành trình trọn vẹn của 1 bức ảnh gửi lên `POST /predict`

Khi khởi chạy API cục bộ (`python -m uvicorn digit_dl.api:app --host 127.0.0.1 --port 8002`) và upload một tệp PNG/JPEG, dữ liệu đi qua đúng 5 bước gọn gàng:

```mermaid
flowchart LR
    U["1. Upload PNG/JPEG<br/>(multipart/form-data)"] --> V["2. Kiểm tra kích thước<br/>& giải mã ảnh thật (Pillow)"]
    V --> P["3. Preprocessing dùng chung<br/>(Grayscale 8×8, Normalize)"]
    P --> M["4. Model đã nạp sẵn 1 lần<br/>(model.eval + inference_mode)"]
    M --> R["5. Softmax → Top label,<br/>scores & model_version"]
```

## 2. Hai nguyên tắc cốt lõi khi vận hành Inference Service

1. **Service TUYỆT ĐỐI KHÔNG train lại khi nhận ảnh mới!**
   - Trọng số được nạp **đúng một lần lúc khởi động server**, đặt cố định ở `model.eval()` và chỉ chạy trong `with torch.inference_mode():`.
   - Nếu một ngày cần cải thiện mô hình trên dữ liệu mới, ta thu thập ảnh, gán nhãn kiểm chứng, chạy lại luồng **train offline**, kiểm tra vượt baseline rồi mới phát hành phiên bản artifact mới.
2. **Tổng 10 xác suất Softmax gần bằng `1.0` KHÔNG chứng minh ảnh là một chữ số!**
   - Nhắc lại bài học cốt lõi từ Bài 05.04: `sum(softmax) == 1.0` là **tính chất đại số cứng của hàm Softmax** trên tập đóng 10 lớp — dù bạn gửi ảnh bức tường trắng, ảnh con mèo hay ảnh chữ `A`, tổng 10 xác suất vẫn luôn bằng `1.0`!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng luồng đóng gói JSON trả về từ một request upload hợp lệ (gồm `predicted_label`, `confidence`, `top_3`, `sum_probs` và `model_version`):

```python
import numpy as np


def format_prediction_response(logits: np.ndarray, classes: list[str], model_version: str) -> dict:
    shifted = logits - np.max(logits)
    probs = np.exp(shifted) / np.sum(np.exp(shifted))
    top_idx = np.argsort(probs)[::-1][:3]
    best = int(top_idx[0])
    return {
        "model_version": model_version,
        "predicted_label": classes[best],
        "confidence": round(float(probs[best]), 4),
        "top_3": [{"label": classes[int(i)], "score": round(float(probs[int(i)]), 4)} for i in top_idx],
        "sum_probs": round(float(probs.sum()), 6),
    }


logits_sample = np.array([-1.2, 0.3, -0.5, 4.1, -2.0, 0.8, -1.5, 0.1, 1.9, -0.4])
resp = format_prediction_response(logits_sample, [str(i) for i in range(10)], "digit-cnn-v1.0.0")
print("JSON response từ API:", resp)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Cả hai Repo đều áp dụng đúng mô hình này: nạp ONNX/PyTorch một lần lúc startup (`lifespan`), kiểm tra byte đầu vào hợp lệ trước khi tiền xử lý, và trả kèm `confidence` + `model_version` để frontend hiển thị minh bạch cho người dùng.

## 5. Tự kiểm tra

**08.01A.** Service có cần train lại khi nhận mỗi ảnh mới không?

**08.01B.** Tổng 10 softmax gần 1 có chứng minh ảnh chắc thuộc một chữ số không?

---

**Đáp án ngắn:**

- **08.01A:** **Không.** Service chỉ nạp artifact đã huấn luyện sẵn một lần lúc khởi động và thực hiện suy luận (`eval` + `inference_mode`), không bao giờ train lại trên từng request.
- **08.01B:** **Không.** Tổng 10 xác suất bằng `1` chỉ là hệ quả toán học tất yếu của hàm Softmax trên tập đóng 10 lớp; mọi bức ảnh kể cả ảnh ngoài miền (không phải chữ số) đều có tổng xác suất bằng `1`.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/05-artifacts-and-reloading.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/02-input-errors-and-limits.md)
