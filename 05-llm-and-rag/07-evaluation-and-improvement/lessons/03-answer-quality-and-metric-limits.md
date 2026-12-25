# Bài 07.03 — Đo câu trả lời: đúng, đủ và bám nguồn

## 1. Tại sao không thể chấm RAG chỉ bằng 1 con số đơn giản?

Một câu trả lời RAG tốt phải đồng thời đạt **3 tiêu chí**:
1. **Correctness (Đúng):** đúng giá trị, đúng kết luận so với đáp án chuẩn.
2. **Completeness (Đủ):** giữ đủ các điều kiện và ngoại lệ quan trọng (ví dụ *"gia hạn 7 ngày nếu chưa có người đặt trước"*).
3. **Faithfulness / Groundedness (Bám nguồn):** mọi khẳng định (claim) đều thực sự được hỗ trợ bởi đoạn nguồn trích dẫn, không tự thêm thắt bên ngoài.

## 2. Hai cái bẫy Metric Proxy rất dễ đánh lừa người mới

| Metric Proxy hay dùng | Nó thực sự đo cái gì? | Vì sao KHÔNG ĐỦ để kết luận câu trả lời đúng? |
| --- | --- | --- |
| **Citation ID hợp lệ** (`cid in context_ids`) | Chỉ kiểm tra định dạng ID nguồn có tồn tại trong context đã gửi | **KHÔNG chứng minh faithfulness!** Model vẫn có thể dẫn đúng ID `doc_fee#0` rồi viết sai số tiền hoặc đảo ngược khẳng định |
| **ROUGE / Overlap từ vựng** | Đo tỷ lệ từ trùng nhau giữa câu sinh ra và câu mẫu | **ROUGE cực cao vẫn có thể SAI con số hoặc đảo ngược nghĩa!** Xem ví dụ ngay bên dưới |

Hãy nhìn cặp câu sau:
- Đáp án chuẩn: *"Phí thẻ thành viên mỗi năm là **120.000đ** và **không** hoàn lại."*
- Câu model trả lời: *"Phí thẻ thành viên mỗi năm là **20.000đ** và **được** hoàn lại."*

Hai câu trùng nhau tới **85% số từ** → điểm **ROUGE rất cao (~0.85)**, nhưng **cả số tiền lẫn ý nghĩa đều SAI HOÀN TOÀN!**

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để chứng kiến tận mắt: một câu sai hoàn toàn số tiền và đảo ngược ý vẫn đạt F1 từ vựng (tương tự ROUGE-1) trên `0.85`:

```python
def word_overlap_f1(pred: str, gold: str) -> float:
    p_toks = pred.lower().split()
    g_toks = gold.lower().split()
    common = sum(1 for t in p_toks if t in g_toks)
    if not p_toks or not g_toks or common == 0:
        return 0.0
    prec = common / len(p_toks)
    rec = common / len(g_toks)
    return 2 * prec * rec / (prec + rec)


gold = "Phí thẻ thành viên mỗi năm là 120.000đ và không hoàn lại"
wrong_pred = "Phí thẻ thành viên mỗi năm là 20.000đ và được hoàn lại"

print(f"Word-overlap F1 (giống ROUGE-1): {word_overlap_f1(wrong_pred, gold):.3f} (rất cao!)")
print("Kiểm tra con số 120.000đ có khớp không:", "120.000đ" in wrong_pred)
print("Kiểm tra điều kiện 'không hoàn lại':   ", "không hoàn lại" in wrong_pred)
```

## 4. Cách chấm thực tế đáng tin cậy hơn

- Kết hợp **kiểm tra cứng bằng code** (schema, citation ID trong context, con số/từ khóa cốt lõi, quyết định abstain đúng/sai) với **chấm mẫu thủ công bởi con người** (đặc biệt trên tập lỗi!) và/hoặc **LLM-as-a-Judge có hiệu chuẩn** so với nhãn người chấm.

## 5. Tự kiểm tra

**07.03A.** Citation ID hợp lệ có chứng minh faithfulness không?

**07.03B.** ROUGE cao có bảo đảm mọi con số đúng không?

---

**Đáp án ngắn:**

- **07.03A:** **Không.** Citation ID hợp lệ chỉ xác nhận ID đó nằm trong context đã gửi; model vẫn có thể diễn giải sai, đảo nghĩa hoặc bịa thêm chi tiết không được đoạn nguồn hỗ trợ.
- **07.03B:** **Không.** ROUGE chỉ đo độ trùng lặp bề mặt của từ/n-gram; hai câu trùng phần lớn chữ nhưng lệch đúng con số (120.000đ vs 20.000đ) hoặc mất từ phủ định vẫn cho ROUGE rất cao.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/04-error-analysis-and-experiments.md)
