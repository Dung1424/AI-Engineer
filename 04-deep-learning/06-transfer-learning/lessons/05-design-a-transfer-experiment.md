# Bài 06.05 — Thiết kế một thí nghiệm transfer có thể tin được

## 1. Phân biệt rõ: Smoke Test kỹ thuật vs Đánh giá chất lượng thật

Trong lab học của Phần 06 (`python 06-transfer-learning/example.py`), ta chạy 1 bước cập nhật head trên 4 ảnh mẫu để kiểm tra cơ chế `requires_grad` và shape.

**Ranh giới bắt buộc phải rõ ràng:**
- Chạy 1 bước trên 4 ảnh là **Smoke Test kỹ thuật** (kiểm tra code chạy không lỗi, đúng lớp được cập nhật).
- Nó **TUYỆT ĐỐI KHÔNG đủ** để công bố chất lượng hay kết luận Transfer Learning tốt hơn mô hình từ đầu! Đánh giá nghiêm túc đòi hỏi: tập Train/Val/Test đủ lớn chia sạch, baseline đối chiếu công bằng (ví dụ `TinyCNN` từ đầu), huấn luyện đến hội tụ theo Validation, và báo cáo lỗi trên tập Test giữ riêng.

## 2. Nhật ký thí nghiệm tối thiểu để phân biệt hai lần thử "cùng là ResNet18"

Nếu hai người cùng ghi trong báo cáo *"Thử nghiệm ResNet18 đạt 88% và 94%"*, người đọc hoàn toàn không hiểu chuyện gì đã tạo ra chênh lệch 6%! Để so sánh công bằng và tái lập được, **mỗi lần thử Transfer Learning bắt buộc phải ghi rõ tối thiểu các trường sau**:

| Hạng mục bắt buộc ghi | Ví dụ cụ thể |
| --- | --- |
| **Nguồn trọng số (`weights`)** | `None` (từ đầu) vs `ResNet18_Weights.IMAGENET1K_V1` |
| **Chiến lược đóng băng (`freeze_policy`)** | `head_only` (BN eval) vs `unfreeze_layer4 + fc` |
| **Preprocessing & Augmentation** | Resize `224×224`, chuẩn hóa ImageNet, xoay ±10° |
| **Siêu tham số huấn luyện** | `optimizer`, `lr` từng nhóm lớp, `batch_size`, `epochs`, `weight_decay` |
| **Dữ liệu & Seed** | Phiên bản split (`split_manifest`), `seed`, `device` |
| **Kết quả đối chiếu** | Best `val_loss` / `val_acc` (và `test` chỉ 1 lần cho ứng viên chốt) |

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo một bản ghi thí nghiệm JSON có cấu trúc chuẩn giúp so sánh trực diện hai cấu hình ResNet18 mà không bị mơ hồ:

```python
import json

experiments = [
    {
        "run_id": "exp-01-head-only",
        "arch": "resnet18",
        "weights": "IMAGENET1K_V1",
        "freeze_policy": "backbone_frozen_bn_eval",
        "lr": {"fc": 1e-3},
        "epochs": 10,
        "seed": 42,
        "best_val_acc": 0.892,
    },
    {
        "run_id": "exp-02-finetune-l4",
        "arch": "resnet18",
        "weights": "IMAGENET1K_V1",
        "freeze_policy": "unfreeze_layer4_and_fc",
        "lr": {"layer4": 1e-4, "fc": 1e-3},
        "epochs": 10,
        "seed": 42,
        "best_val_acc": 0.941,
    },
]

print(json.dumps(experiments, indent=2, ensure_ascii=False))
```

## 4. Liên hệ thực tế với các Repo AI

- Khi bạn nâng cấp mô hình trong **Repo 04 (`projects/04-image-classifier`)** hoặc so sánh 2 phiên bản bộ lọc cảm xúc trong **Repo 12 (`projects/12-video-analytics`)**, nhật ký cấu hình gọn dạng JSON/Markdown như trên chính là thứ giúp bạn chứng minh phiên bản mới thực sự tốt hơn chứ không phải ăn may.

## 5. Tự kiểm tra

**06.05A.** Một bước train head trên 4 ảnh có đủ công bố chất lượng transfer learning không?

**06.05B.** Cần ghi những gì để phân biệt hai lần thử dùng cùng tên ResNet18?

---

**Đáp án ngắn:**

- **06.05A:** **Không.** Một bước trên 4 ảnh chỉ là smoke test kiểm tra code/luồng hoạt động, hoàn toàn không đủ cỡ mẫu, chưa qua hội tụ hay đánh giá Validation/Test độc lập để công bố chất lượng.
- **06.05B:** Cần ghi rõ tối thiểu: nguồn `weights` (`None` hay pretrained cụ thể), chiến lược đóng băng/mở khóa lớp (kèm chế độ BatchNorm), preprocessing/augmentation, optimizer & learning rate từng nhóm, số epoch/batch size, seed, và phiên bản split dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md) · [Bài tiếp](../../07-image-project/lessons/01-task-and-data-contract.md)
