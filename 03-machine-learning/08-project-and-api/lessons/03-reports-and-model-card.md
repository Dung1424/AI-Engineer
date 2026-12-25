# Bài 08.03 — Đọc report, lỗi và model card như một người kiểm chứng

## 1. Đừng chỉ tin một con số — hãy kiểm tra toàn bộ hồ sơ bằng chứng

Khi một đồng nghiệp gửi bạn kết quả: *"Model ticket mới đạt `AP ≈ 0.834`!"*, phản xạ của một kỹ sư ML có trách nhiệm không phải là khen ngay, mà là mở 4 tệp bằng chứng ra kiểm tra:

| Tệp báo cáo | Câu hỏi kiểm chứng cần trả lời |
| --- | --- |
| `split_manifest.json` | Tập `train`, `validation`, `test` có **giao nhau bằng rỗng (`0` ticket trùng ID)** không? Tỷ lệ lớp `1/0` có khớp không? |
| `metrics.json` | Model có thắng rõ rệt **baseline đơn giản** không? Điểm trên `CV`, `Val` và `Test` có gần nhau không? |
| `error_analysis` / bảng lỗi | Nhóm lát cắt nào sai nhiều nhất? Những ca FP/FN nghiêm trọng nhất trông như thế nào? |
| `model_card.md` | Model được huấn luyện trên dữ liệu nào (giả lập hay thật?), phạm vi hợp lệ và giới hạn đã nêu rõ chưa? |

## 2. Vì sao `AP ≈ 0.834` trên project KHÔNG phải cam kết ngoài thực tế?

Trong project Chặng 3, dữ liệu `tickets.csv` là **dữ liệu giả lập (synthetic)** sinh bởi `build_datasets.py` trong điều kiện sạch, phân phối ổn định và không có sự trôi dữ liệu theo mùa.

Vì vậy, kết quả **`AP ≈ 0.834`** chỉ chứng minh rằng **quy trình huấn luyện, tiền xử lý và đánh giá hoạt động nhất quán trên bộ dữ liệu mẫu này** — hoàn toàn **KHÔNG phải cam kết** hệ thống sẽ đạt `AP ≈ 0.834` khi đưa lên ticket thật của doanh nghiệp (nơi có tiếng lóng, dữ liệu thiếu mới, quy trình thay đổi và concept drift).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây viết một hàm kiểm chứng tự động `verify_split_manifest` giống cách các hệ thống CI/CD kiểm tra rò rỉ ID trước khi cho phép phát hành mô hình:

```python
import json

# Mô phỏng nội dung tệp split_manifest.json
split_manifest = {
    "train_ids": ["T001", "T002", "T003", "T004", "T005"],
    "val_ids": ["T006", "T007"],
    "test_ids": ["T008", "T009", "T003"],  # cố tình gài 1 ID trùng T003!
}


def audit_split_manifest(manifest: dict[str, list[str]]) -> list[str]:
    train_set = set(manifest["train_ids"])
    val_set = set(manifest["val_ids"])
    test_set = set(manifest["test_ids"])

    issues = []
    if overlap := (train_set & val_set):
        issues.append(f"RÒ RỈ train ∩ val: {sorted(overlap)}")
    if overlap := (train_set & test_set):
        issues.append(f"RÒ RỈ train ∩ test: {sorted(overlap)}")
    if overlap := (val_set & test_set):
        issues.append(f"RÒ RỈ val ∩ test: {sorted(overlap)}")
    return issues


findings = audit_split_manifest(split_manifest)
print("Nội dung manifest:", json.dumps(split_manifest))
if findings:
    print("CẢNH BÁO KIỂM CHỨNG THẤT BẠI:")
    for item in findings:
        print(" -", item)
else:
    print("ĐẠT: Không có ticket nào nằm trùng hai tập.")
```

## 4. Model Card cần tối thiểu 5 mục nào?

Một **Model Card** ngắn gọn nhưng hữu ích thực tế luôn trả lời thẳng 5 câu hỏi:

1. **Mục đích sử dụng:** Dự đoán việc gì, tại thời điểm nào trong quy trình nghiệp vụ?
2. **Dữ liệu huấn luyện:** Nguồn gốc, thời gian thu thập, số dòng, có phải dữ liệu giả lập hay đã ẩn danh không?
3. **Kết quả định lượng:** So sánh với baseline, kèm khoảng dao động CV và điểm trên từng lát cắt quan trọng.
4. **Giới hạn & rủi ro đã biết:** Trường hợp nào mô hình hay sai (ví dụ: ticket quá ngắn, kênh mới chưa từng xuất hiện)?
5. **Điều kiện cần huấn luyện lại:** Metric hoặc độ trôi dữ liệu tụt tới mức nào thì phải kích hoạt retrain?

## 5. Liên hệ thực tế với các Repo AI

- **Repo 08–12 (`docs/EVALUATION.md`):** Trong kho dự án thực tế của chính lộ trình này, mỗi Repo đều có tài liệu đánh giá riêng ghi rõ bộ test, phương pháp đo, điểm đạt được và **những hạn chế chưa giải quyết** — đúng tinh thần Model Card kiểm chứng được.

## 6. Tự kiểm tra

**08.03A.** File nào giúp kiểm tra một ticket có nằm trong hai tập cùng lúc không?

**08.03B.** AP≈0.834 trong bài có phải cam kết hệ thống trên ticket thật đạt tương tự không?

---

**Đáp án ngắn:**

- **08.03A:** Tệp **`split_manifest.json`**, vì nó lưu danh sách ID của từng tập (`train`, `validation`, `test`) để kiểm tra giao nhau bằng rỗng.
- **08.03B:** **Không.** Con số `AP ≈ 0.834` chỉ đo trên dữ liệu giả lập `tickets.csv` của bài học; ticket thật có phân phối, ngôn ngữ và nhiễu khác hẳn nên phải đo lại trên dữ liệu thật trước khi đưa ra bất kỳ cam kết nào.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/02-training-command.md) · [Bài tiếp](../../08-project-and-api/lessons/04-artifacts-and-reproducibility.md)
