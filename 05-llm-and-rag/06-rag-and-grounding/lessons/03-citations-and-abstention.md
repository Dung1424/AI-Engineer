# Bài 06.03 — Có nguồn, được nguồn hỗ trợ và biết từ chối

## 1. Ba trạng thái khác hẳn nhau trong RAG (đừng gộp làm một!)

Khi đánh giá một hệ thống hỏi đáp có nguồn, có tới **3 nấc thang khác biệt rõ rệt**:

```mermaid
flowchart LR
    N1["1. Có Hit (Retrieval trúng chủ đề)<br/>Tìm ra đúng file chính sách thẻ"] --> N2["2. Đủ Căn cứ (Has Answer)<br/>Trong đoạn đó THỰC SỰ có giá trị cần tìm"]
    N2 --> N3["3. Được Nguồn Hỗ Trợ (Faithful)<br/>Câu trả lời đúng con số & giữ đủ ngoại lệ"]
```

### Bẫy lớn nhất của RAG: Câu hỏi "gần miền" (*near-domain unanswerable*)!

Hãy xem một tình huống cực kỳ đời thường:
- Trong kho Thư viện Mây có file `policy-membership.md` ghi rõ: *"Phí thẻ thành viên mỗi năm là 120.000đ. Sinh viên được miễn phí."* — **nhưng KHÔNG HỀ nhắc đến phí cấp lại thẻ khi bị mất!**
- Người dùng hỏi: *"Phí làm lại thẻ thành viên bị mất là bao nhiêu?"*

Điều gì sẽ xảy ra?
1. Bộ Retrieval (cả TF-IDF lẫn Semantic Embedding) sẽ **tìm trúng phóc file `policy-membership.md`** với điểm rất cao (vượt xa `min_score`!) vì trùng đầy từ khóa *"phí"*, *"thẻ thành viên"*!
2. Nhưng **tìm đúng tài liệu KHÔNG đồng nghĩa có đáp án!** File đó không hề ghi mức phí cấp lại thẻ!
3. Vì điểm Retrieval vẫn **vượt threshold**, một bộ lọc chỉ dựa vào `score >= min_score` (như chế độ `offline_extractive`) **có thể vẫn không từ chối được** — lúc này tầng đọc hiểu/kiểm chứng ngữ nghĩa (hoặc LLM với luật `abstain` chặt) mới có khả năng nhận ra đoạn nguồn thiếu đúng giá trị đang hỏi và chủ động từ chối!

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng chính xác 3 trường hợp: có đáp án, hoàn toàn ngoài miền (bị chặn bởi threshold), và **gần miền nhưng thiếu giá trị cần tìm** (vượt threshold nhưng vẫn cần abstain!):

```python
threshold = 0.25
cases = [
    {"q": "Phí thẻ thành viên mỗi năm?", "top_score": 0.84, "doc_has_answer": True},
    {"q": "Giá vé xem phim cuối tuần?", "top_score": 0.04, "doc_has_answer": False},
    {"q": "Phí cấp lại thẻ thành viên khi mất?", "top_score": 0.62, "doc_has_answer": False},
]

for c in cases:
    passes_threshold = c["top_score"] >= threshold
    ideal_action = "TRẢ LỜI" if c["doc_has_answer"] else "TỪ CHỐI (Abstain)"
    threshold_only_action = "TRẢ LỜI" if passes_threshold else "TỪ CHỐI (Abstain)"
    mismatch = " <-- LỖI: vượt threshold nhưng nguồn không có đáp án!" if ideal_action != threshold_only_action else ""
    print(f"Q: {c['q']:36s} | score={c['top_score']:.2f} | chỉ dùng threshold: {threshold_only_action:17s} | Đúng phải là: {ideal_action}{mismatch}")
```

## 3. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 10 (`projects/10-ops-copilot-agent`):** Bộ kiểm thử luôn có riêng nhóm câu hỏi **gần miền nhưng không có đáp án** để kiểm tra hệ thống có biết dừng lại nói *"Sổ tay chưa quy định trường hợp này"* thay vì đoán bừa một con số gần giống hay không.

## 4. Tự kiểm tra

**06.03A.** Tìm đúng tài liệu có đồng nghĩa có đáp án không?

**06.03B.** Một câu gần miền nhưng không có giá trị cần tìm có thể vượt threshold không?

---

**Đáp án ngắn:**

- **06.03A:** **Không.** Tài liệu đúng chủ đề vẫn có thể không nhắc tới con số, ngoại lệ hoặc chi tiết cụ thể mà câu hỏi đang tìm; khi đó hệ thống phải biết từ chối (`abstain`).
- **06.03B:** **Có.** Câu hỏi gần miền chia sẻ nhiều từ khóa/ngữ nghĩa với tài liệu trong kho nên điểm tương đồng rất dễ vượt `threshold`, dù trong đoạn văn thực tế không chứa đáp án.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/02-context-packing-and-evidence.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/04-untrusted-context-and-tool-boundaries.md)
