# Bài 05.01 — Ingestion: từ file nguồn tới tài liệu có danh tính

## 1. "Rác vào → Rác ra": vì sao Parser hỏng giết chết cả hệ thống RAG?

Nhiều kỹ sư dồn hết tâm sức chọn LLM thật lớn nhưng lại bỏ qua bước đầu tiên: **Ingestion (đọc file gốc, làm sạch văn bản và gắn metadata danh tính)**.

Hãy xem một lỗi thực tế kinh điển:
- File bảng PDF/Markdown gốc viết: *"Phạt trễ hạn: **2.000đ mỗi ngày**."*
- Bộ parser đọc bảng lỗi làm rơi mất cột đơn vị `"mỗi ngày"`, chỉ còn lại chuỗi: *"Phạt trễ hạn: 2.000đ."*
- Khi đó, **dù Retrieval tìm trúng 100% file đúng**, câu trả lời tạo ra vẫn **SAI NGHIÊM TRỌNG** (khách tưởng trễ 10 ngày cũng chỉ bị phạt 2.000đ thay vì 20.000đ!).

```mermaid
flowchart LR
    F["Tệp nguồn<br/>(Markdown / PDF / HTML)"] --> P["1. Parser<br/>(Giữ nguyên bảng, tiêu đề, đơn vị & ngoại lệ)"]
    P --> M["2. Gắn Danh tính (Metadata)<br/>doc_id, source_path, title, content_hash (SHA-256), updated_at"]
    M --> C["3. Sẵn sàng Chunking & Indexing"]
```

## 2. Hiểu đúng vai trò của `content_hash` (`SHA-256`)

Khi ingest mỗi tệp, ta thường tính mã băm `SHA-256` của nội dung (`content_hash`):

- **Hash dùng để làm gì?** Để phát hiện nhanh tệp có bị chỉnh sửa hay trùng lặp không (tạo phiên bản và quyết định khi nào cần reindex).
- **Hash KHÔNG chứng minh điều gì?** **`content_hash` KHÔNG hề chứng minh chính sách trong tệp là thật, mới nhất hay hợp pháp!** Một tài liệu bịa đặt hoặc chính sách lỗi thời từ năm 2020 vẫn có mã `SHA-256` hợp lệ hoàn hảo. Tính xác thực nghiệp vụ đến từ quy trình kiểm duyệt nguồn dữ liệu, không phải từ hàm băm.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo bản ghi tài liệu đã ingest kèm `doc_id` và `content_hash`, đồng thời minh họa lỗi parser làm rơi mất đơn vị:

```python
import hashlib


def ingest_markdown(doc_id: str, path: str, raw_text: str) -> dict:
    cleaned = "\n".join(line.rstrip() for line in raw_text.strip().splitlines())
    content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
    return {
        "doc_id": doc_id,
        "source_path": path,
        "content_hash": content_hash[:16],
        "char_len": len(cleaned),
        "text": cleaned,
    }


doc_ok = ingest_markdown("policy-late", "docs/late.md", "Phạt trễ hạn: 2.000đ mỗi ngày.")
doc_broken_parser = ingest_markdown("policy-late", "docs/late.md", "Phạt trễ hạn: 2.000đ.")

print("Bản đúng:         ", doc_ok)
print("Bản mất đơn vị:   ", doc_broken_parser)
print("Hash khác nhau -> phát hiện thay đổi nội dung:", doc_ok["content_hash"] != doc_broken_parser["content_hash"])
```

## 4. Tự kiểm tra

**05.01A.** Parser làm mất đơn vị “mỗi ngày” có thể gây lỗi dù retrieval đúng file không?

**05.01B.** Hash nội dung có chứng minh chính sách là thật không?

---

**Đáp án ngắn:**

- **05.01A:** **Có.** Dù retrieval tìm chính xác file nguồn, dữ liệu đầu vào đã mất đơn vị `"mỗi ngày"` sẽ khiến câu trả lời trích xuất/sinh ra bị sai hoàn toàn về nghĩa.
- **05.01B:** **Không.** Hash nội dung (`SHA-256`) chỉ xác định danh tính/phiên bản và phát hiện thay đổi byte của văn bản, hoàn toàn không chứng minh nội dung chính sách đó đúng sự thật hay đang có hiệu lực.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/02-chunks-and-overlap.md)
