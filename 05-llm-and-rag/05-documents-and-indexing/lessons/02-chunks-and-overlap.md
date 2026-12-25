# Bài 05.02 — Chunking và overlap bằng ví dụ nhỏ

## 1. Tại sao phải cắt tài liệu thành Chunk và chừa Overlap?

Một tài liệu dài hàng chục trang không thể nhét nguyên xi vào mọi prompt — vừa tốn chi phí, vừa làm loãng điểm tìm kiếm Cosine. **Chunking** cắt tài liệu thành các đoạn ngắn vừa phải để lập chỉ mục, kèm **Overlap (phần gối lên nhau)** để một câu quan trọng nằm ngay mép cắt không bị chẻ đôi làm mất vế điều kiện!

> **Kéo thử trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Chunk & Overlap**, mặc định đã đặt sẵn đúng bộ số **`350` ký tự, `max_chars = 100`, `overlap = 20`** — bạn sẽ thấy ngay **5 dải chunk** gối lên nhau `[0, 100), [80, 180), [160, 260), [240, 340), [320, 350)`!

![Năm khoảng chunk trên cùng một trục ký tự](../../figures/chunk-overlap.png)

## 2. Tự tính tay số chunk và nhớ rõ đơn vị `max_chars` ≠ `token`

1. **Ví dụ `350` ký tự, `max_chars = 100`, `overlap = 20`:**
   - Bước trượt (`stride`) = `max_chars - overlap` = $100 - 20 = 80$ ký tự.
   - Các khoảng nửa mở `[start, end)` (độ dài `end - start`):
     1. `[0, 100)` — 100 ký tự
     2. `[80, 180)` — 100 ký tự (trùng `[80, 100)` với chunk 1)
     3. `[160, 260)` — 100 ký tự
     4. `[240, 340)` — 100 ký tự
     5. `[320, 350)` — 30 ký tự (chunk cuối chạm hết văn bản)
   - Tổng cộng tạo ra đúng **`5` chunk**!
2. **Đừng nhầm `max_chars = 420` là chính xác `420` token!**
   - `max_chars` đếm **ký tự Unicode** (baseline đơn giản, dễ kiểm tra offset `[start, end)` để tô sáng dẫn nguồn).
   - Số **token** phụ thuộc hoàn toàn vào tokenizer của từng LLM (420 ký tự tiếng Việt có thể là ~120–200 token, không phải 420 token).

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự cắt chuỗi `350` ký tự theo `max_chars = 100, overlap = 20` và kiểm chứng đúng 5 khoảng offset:

```python
def chunk_offsets(text_len: int, max_chars: int, overlap: int) -> list[tuple[int, int]]:
    assert 0 <= overlap < max_chars, "overlap phải nhỏ hơn max_chars!"
    step = max_chars - overlap
    spans = []
    start = 0
    while start < text_len:
        end = min(text_len, start + max_chars)
        spans.append((start, end))
        if end >= text_len:
            break
        start += step
    return spans


spans = chunk_offsets(text_len=350, max_chars=100, overlap=20)
print(f"Tổng số chunk tạo ra: {len(spans)}")
for idx, (s, e) in enumerate(spans, start=1):
    print(f"  Chunk #{idx}: [{s:3d}, {e:3d}) -> độ dài = {e - s:3d} ký tự")
```

## 4. Lỗi hay gặp ngoài thực tế

- **Cắt ngang bảng biểu Markdown hoặc tách điều kiện ngoại lệ sang chunk khác:** Khi câu *"Được gia hạn 7 ngày"* nằm cuối Chunk 1 còn vế *"trừ sách giáo trình và sách đã có người đặt trước"* rơi sang đầu Chunk 2, câu trả lời rất dễ thiếu điều kiện! Cần kết hợp chia theo cấu trúc tiêu đề (`##`, `###`) và giữ metadata tiêu đề cha cho mọi chunk.

## 5. Tự kiểm tra

**05.02A.** 350 ký tự, max100, overlap20 tạo bao nhiêu chunk theo ví dụ?

**05.02B.** max_chars=420 có nghĩa chính xác 420 token không?

---

**Đáp án ngắn:**

- **05.02A:** Tạo ra **`5` chunk**: `[0, 100), [80, 180), [160, 260), [240, 340), [320, 350)`.
- **05.02B:** **Không.** `max_chars = 420` tính theo số ký tự Unicode, còn số token phụ thuộc vào tokenizer của từng LLM và nhìn chung khác với số ký tự.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/01-ingestion-and-metadata.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/03-index-artifacts-and-refresh.md)
