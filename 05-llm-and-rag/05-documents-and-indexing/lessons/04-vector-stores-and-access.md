# Bài 05.04 — Vector store và quyền truy cập nằm ở đâu

## 1. Vector Database làm gì — và KHÔNG làm gì?

Với vài trăm hoặc vài nghìn chunk, một ma trận NumPy/scikit-learn trong RAM tìm kiếm trong chưa tới 2 mili-giây — chưa cần cài thêm hệ quản trị cơ sở dữ liệu phức tạp. Khi kho tài liệu phình lên hàng trăm nghìn hoặc hàng triệu chunk (cần cập nhật lẻ, lọc metadata nhanh, phân tán nhiều máy), ta mới dùng **Vector Database** (như Qdrant, pgvector, Milvus, Chroma).

**Hiểu đúng vai trò:**
- **Vector Database CHỈ làm nhiệm vụ lưu trữ chunk + metadata và truy xuất gần đúng nhanh (`ANN search`) theo vector + bộ lọc metadata.**
- **Vector Database KHÔNG tự tạo câu trả lời như LLM!** Việc tổng hợp ngôn ngữ tự nhiên vẫn thuộc về tầng Generator (LLM).

## 2. Bảo mật doanh nghiệp: Lọc quyền truy cập (ACL) & Cache theo Quyền + Phiên bản!

Đây là lỗi bảo mật nghiêm trọng nhất khi đưa RAG vào công ty thật:

```mermaid
flowchart LR
    U["Nhân viên phòng Marketing<br/>(role: marketing)"] --> ACL["1. Pre-filter ACL NGAY trong Retrieval<br/>(CHỈ tìm trên chunk public + marketing)"]
    ACL -->|"Chặn sạch tài liệu HR / Lương thưởng"| CTX["2. Context an toàn"]
    CTX --> CACHE["3. Cache Key PHẢI gồm:<br/>(query, user_roles, index_fingerprint)"]
```

Hãy nghĩ xem điều gì xảy ra nếu bạn cache câu trả lời chỉ theo khóa `cache[question]`:
1. Giám đốc HR hỏi *"Mức thưởng cuối năm của phòng kỹ thuật?"* → RAG tra tài liệu mật HR, trả lời và lưu vào `cache[question]`.
2. 5 phút sau, thực tập sinh hỏi đúng câu đó → nếu cache không kiểm tra **quyền truy cập (`user_roles` / `tenant_id`)**, hệ thống **làm lộ ngay dữ liệu mật HR**!
3. Tương tự, nếu chính sách vừa cập nhật sang `index_fingerprint` mới mà cache không chứa phiên bản index, người dùng sẽ nhận lại câu trả lời cũ đã hết hạn!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa lọc quyền truy cập **trước khi xếp hạng (pre-filtering)** và cách tạo khóa cache an toàn kèm đủ `roles` và `index_fingerprint`:

```python
chunks = [
    {"id": "pub#0", "allowed_roles": {"all"}, "score": 0.72, "text": "Lịch nghỉ lễ chung của công ty."},
    {"id": "hr#0", "allowed_roles": {"hr", "admin"}, "score": 0.95, "text": "Bảng lương và quỹ thưởng nội bộ HR."},
]


def retrieve_with_acl(user_roles: set[str]) -> list[dict]:
    allowed = [c for c in chunks if c["allowed_roles"] & (user_roles | {"all"})]
    return sorted(allowed, key=lambda c: c["score"], reverse=True)


def make_safe_cache_key(question: str, user_roles: set[str], index_fingerprint: str) -> tuple:
    return (question.strip().lower(), tuple(sorted(user_roles)), index_fingerprint)


print("Nhân viên thường thấy:", [c["id"] for c in retrieve_with_acl({"staff"})])
print("Nhân sự HR thấy:      ", [c["id"] for c in retrieve_with_acl({"hr"})])
print("Cache key an toàn:    ", make_safe_cache_key("Quỹ thưởng?", {"staff"}, "fp-v2"))
```

## 4. Tự kiểm tra

**05.04A.** Vector database có tự tạo câu trả lời như LLM không?

**05.04B.** Cache câu trả lời có cần xét quyền/phiên bản nguồn không?

---

**Đáp án ngắn:**

- **05.04A:** **Không.** Vector database chỉ lưu trữ vector/metadata và thực hiện truy vấn tìm kiếm tương đồng (retrieval); việc sinh câu trả lời thuộc về LLM.
- **05.04B:** **Có, bắt buộc.** Nếu khóa cache không bao gồm quyền truy cập (`roles/tenant`) và phiên bản nguồn (`index_fingerprint`), hệ thống có thể làm rò rỉ tài liệu mật sang người không có quyền hoặc trả lại thông tin lỗi thời.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/03-index-artifacts-and-refresh.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/01-offline-and-online-flows.md)
