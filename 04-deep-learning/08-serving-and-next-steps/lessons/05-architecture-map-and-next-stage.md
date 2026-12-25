# Bài 08.05 — Các nhánh DL tiếp theo và đường sang LLM

## 1. Bản đồ các nhánh Thị giác máy tính sau bài toán Phân loại ảnh

Project `digit_dl` vừa xong là bài toán **Image Classification** (cả bức ảnh → **1 nhãn duy nhất**). Ngoài thực tế, Computer Vision mở rộng thành 4 cấp độ khác nhau rõ rệt về **dạng nhãn (target)** cần gán:

| Bài toán Thị giác | Dạng nhãn (Target) cần chuẩn bị | Ứng dụng thực tế & Repo liên quan |
| --- | --- | --- |
| **Classification (Phân loại)** | **1 nhãn cho cả bức ảnh** (ví dụ: chữ số `8`, cảm xúc `Happy`) | `digit_dl`, Repo 04 (`04-image-classifier`), nhánh cảm xúc Repo 12 |
| **Object Detection (Phát hiện)** | Danh sách **tọa độ khung bao (`[x, y, w, h]`) + nhãn lớp** cho từng vật thể | YOLO đếm xe & YuNet tìm khuôn mặt trong **Repo 12 (`12-video-analytics`)** |
| **Pose Estimation (Ước lượng tư thế)** | Khung bao + **tọa độ các khớp xương (`keypoints`)** của từng người | YOLO11s-Pose phát hiện ngã đột ngột trong **Repo 12** |
| **Segmentation (Phân vùng)** | **Mặt nạ nhãn cho TỪNG PIXEL** (một ma trận `[H, W]` cùng cỡ ảnh, mỗi pixel mang 1 mã lớp!) | Tách nền ảnh, phân vùng khối u y tế, bản đồ làn đường xe tự lái |

## 2. Cây cầu thẳng sang Chặng 5 — LLM & RAG: mọi nền tảng bạn vừa học ĐỀU DÙNG LẠI!

Đừng nghĩ sang Chặng 5 (LLM / Transformer) là phải học lại từ con số 0. Trên thực tế, **hầu hết những khái niệm bạn vừa nắm vững ở Chặng 4 vẫn là xương sống của mọi mô hình ngôn ngữ lớn (GPT, Gemini, Llama, Qwen)**:

```mermaid
flowchart LR
    DL["Nền tảng Chặng 4<br/>Deep Learning"] --> L1["Tensor, Shape & Batching<br/>[Batch, Seq_Len, Hidden_Dim]"]
    DL --> L2["nn.Linear & MatMul<br/>(Chiếm >90% tính toán Attention & FFN)"]
    DL --> L3["Logits, Softmax & CrossEntropyLoss<br/>(Dự đoán token tiếp theo trên từ điển K từ)"]
    DL --> L4["Backprop, AdamW, LR & Fine-tuning<br/>(Pretrained → SFT / LoRA fine-tuning)"]
    DL --> L5["eval() / inference_mode() & Giới hạn OOD<br/>(Phục vụ suy luận & chống ảo giác/tự tin ảo)"]
```

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa trực tiếp cầu nối từ **Phân loại 10 chữ số** sang **Dự đoán token tiếp theo của LLM** — cả hai đều dùng chung đúng một phép tính `Logits → Softmax → CrossEntropyLoss`:

```python
import numpy as np

# 1. So sánh dạng nhãn Classification (1 số) vs Segmentation (ma trận HxW từng pixel)
cls_target = 8  # 1 nhãn cho cả ảnh
seg_mask = np.array([
    [0, 0, 1, 1],
    [0, 1, 1, 1],
    [0, 0, 1, 0],
    [0, 0, 0, 0],
])  # 0 = nền, 1 = đối tượng -> mỗi pixel 1 nhãn!
print("Nhãn Classification:", cls_target)
print("Nhãn Segmentation (shape", seg_mask.shape, "):\n", seg_mask)

# 2. Cầu nối LLM: dự đoán token tiếp theo chỉ là phân loại trên tập từ điển!
vocab = ["xin", "chào", "AI", "mèo", "học"]
next_token_logits = np.array([0.4, 3.2, 1.5, -1.0, 0.8])
shifted = next_token_logits - next_token_logits.max()
probs = np.exp(shifted) / np.exp(shifted).sum()
best_tok = vocab[int(probs.argmax())]
print(f"\nLLM next-token prediction -> chọn '{best_tok}' (p={probs.max():.2%})")
```

## 4. Tự kiểm tra

**08.05A.** Segmentation cần nhãn dạng nào khác classification ảnh một nhãn?

**08.05B.** Những khái niệm nào của chặng này còn xuất hiện khi học LLM?

---

**Đáp án ngắn:**

- **08.05A:** Thay vì 1 nhãn duy nhất cho toàn bộ bức ảnh như classification, **segmentation cần mặt nạ nhãn ở mức từng pixel (pixel-level mask)** có cùng kích thước không gian `[H, W]` với ảnh đầu vào.
- **08.05B:** Hầu hết nền tảng cốt lõi đều xuất hiện lại trong LLM: **tensor/shape/batch**, **nhân ma trận & `nn.Linear`**, **logits/softmax/`CrossEntropyLoss`** (dự đoán token tiếp theo), **autograd/backprop/AdamW/learning rate**, **pretrained & fine-tuning** (SFT/LoRA), và kỷ luật **tách train/eval/inference, đánh giá độc lập & kiểm chứng đầu ra**.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/04-completion-project.md)
