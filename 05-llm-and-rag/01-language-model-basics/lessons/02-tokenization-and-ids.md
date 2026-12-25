# Bài 01.02 — Token, ký tự, byte và token ID

## 1. Máy tính không đọc chữ cái — LLM đọc **Token ID**

Trước khi vào mạng Transformer, văn bản của bạn đi qua **Tokenizer** (phổ biến là BPE — *Byte Pair Encoding* hoặc SentencePiece) để chặt thành các mảnh nhỏ gọi là **token**, rồi ánh xạ mỗi token thành một số nguyên gọi là **Token ID**:

```mermaid
flowchart LR
    T["Văn bản thô<br/>'Phí thẻ: á'"] -->|"Tokenizer (BPE / UTF-8)"| TK["Các mảnh token<br/>['Ph', 'í', ' thẻ', ':', ' ', 'á']"]
    TK -->|"Tra từ điển vocab"| ID["Dãy số nguyên Token IDs<br/>[1420, 88, 9102, 25, 220, 1945]"]
```

> **Thử gõ trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Token & Sampling T**, gõ chữ `"á"` hoặc một câu tiếng Việt có dấu để so sánh ngay `len(text)` (số ký tự), số **UTF-8 bytes**, và số **BPE token** ước lượng!

## 2. Hai hiểu nhầm kinh điển về Token và Token ID

1. **`len("á")` KHÔNG luôn bằng số token LLM dùng!**
   - Trong Python, `len("á") == 1` (1 ký tự Unicode).
   - Trong UTF-8, `"á"` chiếm **2 bytes** (`b'\xc3\xa1'`).
   - Tùy từ điển của từng LLM (nhất là tokenizer thiên về tiếng Anh), 1 ký tự tiếng Việt có dấu có thể bị tách thành **1, 2 hoặc thậm chí 3 token**! Do đó, không bao giờ ước lượng chi phí hay giới hạn context chỉ bằng `len(text)` hay số từ tiếng Anh.
2. **Token ID là nhãn định danh (như số báo danh), KHÔNG mang quan hệ độ lớn toán học!**
   - `ID = 100` **KHÔNG hề có nghĩa "gấp đôi"** `ID = 50` về mặt ngữ nghĩa!
   - Hai từ đồng nghĩa như `"lớn"` và `"to"` có thể mang hai ID cách nhau hàng chục nghìn đơn vị (`ID 412` và `ID 89103`). Ý nghĩa chỉ xuất hiện ở bước tiếp theo khi tra bảng **Embedding**.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để so sánh trực tiếp độ dài ký tự, số byte UTF-8 và bảng ánh xạ Token ID rời rạc:

```python
samples = ["a", "á", "Thư viện Mây", "Hello AI"]
print(f"{'Chuỗi':16s} | {'len(chars)':>10} | {'utf8_bytes':>10}")
print("-" * 42)
for s in samples:
    print(f"{s:16s} | {len(s):10d} | {len(s.encode('utf-8')):10d}")

# Minh họa Token ID chỉ là số thứ tự trong từ điển (không so lớn/bé về nghĩa)
vocab = {"phí": 50, "cá": 100, "chi phí": 9120}
print("\nID của 'cá' (100) gấp đôi ID 'phí' (50) nhưng nghĩa hoàn toàn không liên quan:", vocab)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Tiếng Việt có dấu thường tốn gấp ~1.8–2.5 lần số token so với cùng lượng ý bằng tiếng Anh — nên khi đặt `max_tokens` đầu ra hoặc tính chi phí API, kỹ sư luôn đo bằng chính tokenizer của model đang dùng thay vì đoán theo số từ.

## 5. Tự kiểm tra

**01.02A.** len("á") có luôn là số token LLM dùng không?

**01.02B.** ID 100 có nghĩa gấp đôi ID 50 về ngữ nghĩa không?

---

**Đáp án ngắn:**

- **01.02A:** **Không.** `len("á") = 1` chỉ đếm ký tự Unicode, còn tokenizer của LLM (như BPE theo byte) có thể tách `"á"` thành 1 hoặc nhiều token tùy từ điển của model.
- **01.02B:** **Không.** Token ID chỉ là chỉ số tra bảng từ điển rời rạc, không biểu diễn độ lớn hay quan hệ tỷ lệ về mặt ngữ nghĩa.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/01-what-a-language-model-learns.md) · [Bài tiếp](../../01-language-model-basics/lessons/03-embeddings-context-and-position.md)
