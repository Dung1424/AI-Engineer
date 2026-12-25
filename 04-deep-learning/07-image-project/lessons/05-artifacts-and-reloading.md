# Bài 07.05 — Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra

## 1. `state_dict` đứng một mình KHÔNG đủ để phục vụ API an toàn!

Một tệp `model.state_dict()` chỉ chứa các ma trận số thực (trọng số của từng lớp). Nếu bạn chỉ lưu mỗi `state_dict` mà **làm mất danh sách `classes` và cấu hình `preprocessing`**, khi đem ra API bạn sẽ đối mặt với 2 thảm họa:

1. **Mất ý nghĩa đầu ra:** Mô hình trả về chỉ số lớn nhất là `index = 3`, nhưng nếu mất bảng ánh xạ `classes` (ví dụ `["0", "1", ..., "9"]` hay danh sách tên sản phẩm), bạn không biết `3` là nhãn nào hoặc lỡ đổi thứ tự nhãn là trả sai 100%!
2. **Mất giao ước đầu vào:** Nếu mất thông số `image_size`, `mean`, `std`, `grayscale/RGB`, API không biết phải chuẩn hóa bức ảnh upload theo đúng cách lúc train.

Vì vậy, **Artifact Bundle chuẩn** của `digit-dl-export` luôn đóng gói đồng bộ cùng nhau:

```mermaid
flowchart LR
    B["Checkpoint Bundle<br/>(outputs/digit-capstone/)"] --> W["1. model_state_dict<br/>(Trọng số đã chọn theo Val)"]
    B --> C["2. classes & model_config<br/>(Thứ tự nhãn + kiến trúc TinyCNN)"]
    B --> P["3. preprocessing contract<br/>(size=8×8, grayscale, scale, mean/std)"]
    B --> V["4. model_version & sha256<br/>(Truy vết đúng lần train)"]
```

## 2. Bảo mật PyTorch Checkpoint: `weights_only=True` giúp gì và CHƯA đủ ở đâu?

Tương tự `joblib` ở Chặng 3, `torch.load()` mặc định trước đây dùng `pickle` nên có thể thực thi mã độc tùy ý (RCE) nếu mở tệp không đáng tin.

- Trong PyTorch mới, **`torch.load(path, weights_only=True)`** giới hạn trình nạp chỉ cho phép các kiểu dữ liệu tensor/từ điển an toàn, **giảm đáng kể nguy cơ thực thi mã pickle độc hại**.
- **NHƯNG `weights_only=True` KHÔNG có nghĩa bạn được phép tùy tiện nạp mọi file checkpoint trôi nổi không rõ nguồn!** Lý do:
  1. Tệp trọng số không rõ nguồn vẫn có thể bị cài **backdoor / trọng số đầu độc** (trả sai nhãn có chủ đích), sai kiến trúc hoặc làm hỏng hệ thống.
  2. Quy tắc bảo mật sản xuất luôn là: **chỉ nạp checkpoint từ kho lưu trữ tin cậy có kiểm tra nguồn gốc & chữ ký / checksum `SHA-256`**, và ưu tiên `safetensors` / `ONNX` khi chia sẻ trọng số.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cấu trúc một bản kê khai (manifest) đi kèm trọng số để đảm bảo mọi lần nạp lại đều xác minh đủ giao ước đầu vào/đầu ra:

```python
import hashlib
import json

artifact_manifest = {
    "model_version": "digit-cnn-v1.0.0",
    "architecture": "TinyCNN",
    "classes": [str(i) for i in range(10)],
    "preprocessing": {
        "mode": "L",
        "size": [8, 8],
        "scale_max": 255.0,
        "mean": 0.5,
        "std": 0.5,
    },
    "weights_file": "model_weights.pt",
}

raw_manifest = json.dumps(artifact_manifest, sort_keys=True).encode("utf-8")
checksum = hashlib.sha256(raw_manifest).hexdigest()
print("Manifest hợp lệ với", len(artifact_manifest["classes"]), "lớp.")
print("Preprocessing contract:", artifact_manifest["preprocessing"])
print("Manifest SHA-256:", checksum[:20] + "...")
```

## 4. Tự kiểm tra

**07.05A.** Có state_dict nhưng mất classes và preprocessing có đủ bảo đảm kết quả API mang đúng nghĩa không?

**07.05B.** weights_only=True có nghĩa được phép nạp mọi file checkpoint không rõ nguồn không?

---

**Đáp án ngắn:**

- **07.05A:** **Không.** Thiếu `preprocessing` thì ảnh đầu vào có thể bị chuẩn hóa sai lệch so với lúc train, còn thiếu `classes` thì chỉ số đầu ra không còn ánh xạ đáng tin cậy sang tên nhãn thật.
- **07.05B:** **Không.** `weights_only=True` giúp chặn thực thi mã `pickle` tùy ý, nhưng vẫn không đảm bảo tính toàn vẹn, nguồn gốc hay an toàn hành vi của mô hình; chỉ được nạp checkpoint từ nguồn tin cậy có kiểm chứng phiên bản/checksum.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/04-read-reports-and-errors.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/01-upload-api-flow.md)
