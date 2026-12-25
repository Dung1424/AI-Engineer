# Bài 07.04 — Phân tích lỗi rồi cải thiện có bằng chứng

## 1. Nhìn thẳng vào hình minh họa thật của project: `Recall = 1.0` vẫn có thể hỏng `Abstention`!

Một bài học đắt giá bạn sẽ gặp ngay khi chạy `library-rag-evaluate`:

![Recall cao vẫn đi cùng lỗi từ chối trong bộ offline](../../figures/offline-evaluation-limits.png)

Nhìn biểu đồ trên, bạn thấy ngay một thực tế mà không một con số trung bình nào cho thấy nếu bạn gộp tất cả lại:
- Trên các câu hỏi **có đáp án**, bộ tìm kiếm đạt **`Recall = 1.0`** (tìm trúng 100% tài liệu đúng!).
- **NHƯNG** trên các câu hỏi **không có đáp án (gần miền)**, tỷ lệ từ chối đúng (`Abstention accuracy`) lại thấp — vì câu hỏi gần miền có điểm TF-IDF vượt `threshold`, khiến chế độ `offline_extractive` trả nhầm một đoạn không chứa giá trị cần tìm!

**Kết luận:** **`Recall = 1.0` hoàn toàn có thể đi cùng `Abstention` kém!** Vì thế phải luôn báo cáo **tách từng tầng** (Retrieval trên câu có đáp án, Abstention trên câu không có đáp án, và Faithfulness trên câu trả lời).

## 2. Nguyên tắc sửa lỗi từ gốc (Upstream First)

Khi phân tích lỗi RAG, luôn đi ngược từ **đầu ống dẫn (upstream) xuống cuối ống dẫn (downstream)**:

```mermaid
flowchart LR
    U1["1. Parser / Ingestion<br/>(mất bảng, mất đơn vị/điều kiện?)"] --> U2["2. Chunking<br/>(cắt đứt ngoại lệ?)"]
    U2 --> U3["3. Retrieval & Threshold<br/>(bỏ sót tài liệu / lọt câu gần miền?)"]
    U3 --> U4["4. Context Packing<br/>(rơi đoạn đúng vì budget?)"]
    U4 --> U5["5. Prompt & Generator<br/>(chỉ chỉnh/đổi model KHI 1–4 đã sạch!)"]
```

Ví dụ: nếu kiểm tra dữ liệu đã ingest và thấy **parser làm mất vế điều kiện ngoại lệ** (như *"trừ sách giáo trình"*), bạn **PHẢI sửa parser trước** — tuyệt đối **không** tăng kích thước generator lên LLM 70B! Một LLM 70B cũng không thể đọc được vế điều kiện đã bị parser xóa mất trước khi vào index.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa báo cáo phân tích lỗi tách tầng — thấy rõ dù `Recall@3 = 1.00`, hệ thống vẫn đang fail ở nhóm câu hỏi không có đáp án:

```python
eval_rows = [
    {"id": "q1", "answerable": True, "hit_in_top3": True, "abstained": False},
    {"id": "q2", "answerable": True, "hit_in_top3": True, "abstained": False},
    {"id": "q3", "answerable": False, "hit_in_top3": False, "abstained": True},
    {"id": "q4", "answerable": False, "hit_in_top3": False, "abstained": False},  # lỗi gần miền!
]

ans_rows = [r for r in eval_rows if r["answerable"]]
unans_rows = [r for r in eval_rows if not r["answerable"]]

recall_at_3 = sum(r["hit_in_top3"] for r in ans_rows) / len(ans_rows)
abstain_acc = sum(r["abstained"] for r in unans_rows) / len(unans_rows)

print(f"Retrieval Recall@3 (câu có đáp án):        {recall_at_3:.2%}")
print(f"Abstention Accuracy (câu không có đáp án): {abstain_acc:.2%}")
print("Nhận xét: Recall = 100% nhưng vẫn bị lỗi trả lời nhầm ở q4 -> cần nâng cấp logic kiểm chứng/abstain!")
```

## 4. Tự kiểm tra

**07.04A.** Recall=1 có thể đi cùng abstention kém không?

**07.04B.** Nếu parser mất điều kiện, nên thử sửa parser hay tăng size generator trước?

---

**Đáp án ngắn:**

- **07.04A:** **Có.** Hệ thống có thể kéo trúng 100% tài liệu cho câu có đáp án (`Recall = 1`), nhưng đồng thời vẫn để lọt câu gần miền không có đáp án vượt ngưỡng và trả lời nhầm (`abstention` kém).
- **07.04B:** Phải **sửa parser trước** (sửa lỗi từ gốc upstream); tăng kích thước generator không thể khôi phục thông tin điều kiện đã bị mất ngay từ khâu đọc tài liệu.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/03-answer-quality-and-metric-limits.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/01-project-layers.md)
