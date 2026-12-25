# Bài 07.01 — Bộ câu hỏi chuẩn và dev/test cho RAG

## 1. Tại sao không đánh giá RAG bằng cách "hỏi đại 3 câu thấy ổn là xong"?

Một thay đổi tưởng rất vô hại (đổi `chunk_size`, chỉnh ngưỡng `min_score`, thêm câu nhắc vào prompt) có thể làm 3 câu bạn hay thử trông đẹp hơn nhưng âm thầm **làm hỏng 10 câu khác** (ví dụ tăng tỷ lệ từ chối nhầm hoặc làm rơi điều kiện ngoại lệ).

Đánh giá RAG nghiêm túc cần một **bộ câu hỏi chuẩn (Gold Dataset)** chia tách rõ thành 2 tập giống kỷ luật Chặng 3 & Chặng 4:

| Tập dữ liệu | Vai trò duy nhất | Nội dung nên có trong bộ Gold |
| --- | --- | --- |
| **`dev` (Phát triển)** | Dùng để chọn `chunk_size`, `top_k`, **`threshold` (`min_score`)**, chỉnh prompt và phân tích lỗi | Câu hỏi thẳng, câu hỏi đồng nghĩa, câu có điều kiện ngoại lệ, và **câu không có đáp án (unanswerable)** |
| **`test` (Khóa kín)** | Chỉ chạy **sau khi đã chốt cấu hình** để đo ước lượng khách quan cuối cùng | Tuyệt đối **KHÔNG** thử 20 ngưỡng `threshold` trên `test` rồi nhặt số đẹp nhất! |

## 2. Hiểu đúng giới hạn cỡ mẫu của bộ `15` câu giả lập

Project **Thư viện Mây** đi kèm 15 câu hỏi `dev/test` biên soạn sẵn để bạn thực hành toàn bộ quy trình chấm điểm.

**Ranh giới bắt buộc phải trung thực:**
- Bộ 15 câu giả lập **CHỈ là bài tập học quy trình đo đạc** trên 8 tệp Markdown nhỏ sạch.
- Nó **KHÔNG đại diện cho mọi ứng dụng RAG thực tế!** Một hệ thống doanh nghiệp ngoài đời có hàng nghìn PDF lộn xộn, bảng biểu phức tạp, câu hỏi nhiều lượt, từ viết tắt nội bộ và độ đa dạng người dùng lớn hơn gấp nhiều lần — cần tự xây bộ đánh giá riêng từ log câu hỏi thật của người dùng.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cấu trúc tối thiểu của một mẫu Gold Question (có đủ `relevant_docs`, `expected_abstain` và `must_include_facts`) và tách rạch ròi `dev` / `test`:

```python
gold_dataset = [
    {
        "id": "q01",
        "split": "dev",
        "question": "Phí thẻ thành viên mỗi năm bao nhiêu?",
        "relevant_docs": ["policy-membership"],
        "expected_abstain": False,
        "must_include": ["120.000"],
    },
    {
        "id": "q02",
        "split": "dev",
        "question": "Phí gửi xe máy qua đêm tại thư viện?",
        "relevant_docs": [],
        "expected_abstain": True,
        "must_include": [],
    },
    {
        "id": "q03",
        "split": "test",
        "question": "Sinh viên có được miễn phí làm thẻ không?",
        "relevant_docs": ["policy-membership"],
        "expected_abstain": False,
        "must_include": ["miễn phí"],
    },
]

dev_qs = [q for q in gold_dataset if q["split"] == "dev"]
test_qs = [q for q in gold_dataset if q["split"] == "test"]
print(f"Tổng mẫu: {len(gold_dataset)} | dev (dùng tune threshold): {len(dev_qs)} | test (chỉ mở khi chốt): {len(test_qs)}")
```

## 4. Tự kiểm tra

**07.01A.** Threshold nên chọn bằng dev hay bằng test rồi lấy số đẹp nhất?

**07.01B.** Bộ 15 câu giả lập có đại diện mọi ứng dụng RAG không?

---

**Đáp án ngắn:**

- **07.01A:** Bắt buộc chọn bằng tập **`dev`** (tuyệt đối không thử nhiều ngưỡng trên `test` rồi chọn số đẹp nhất vì sẽ làm kết quả test lạc quan giả).
- **07.01B:** **Không.** Bộ 15 câu giả lập chỉ dùng để học quy trình đánh giá RAG; mỗi ứng dụng thực tế có loại tài liệu, ngôn ngữ và phân phối câu hỏi riêng nên cần bộ gold riêng.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/04-untrusted-context-and-tool-boundaries.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md)
