# Bài 05.03 — Index, artifact và cập nhật tài liệu

## 1. Tại sao sửa tệp Markdown trên ổ đĩa KHÔNG tự đổi câu trả lời của API?

Khi chạy lệnh lập chỉ mục `library-rag-index`, hệ thống tạo ra một **Index Artifact đóng băng** (chứa danh sách chunk + ma trận TF-IDF / vector embedding + `index_fingerprint`). Sau đó, API `uvicorn` nạp artifact này vào RAM lúc khởi động để trả lời nhanh trong vài mili-giây.

Do đó, nếu bạn chỉ mở `data/policy.md` sửa phí thẻ từ `120.000đ` thành `150.000đ` và lưu lại:
- **Index đang được API giữ trong RAM (và file artifact cũ) KHÔNG HỀ TỰ THAY ĐỔI!**
- API vẫn tiếp tục trả lời số cũ `120.000đ` cho tới khi bạn chạy lại quy trình **Refresh (Reindex → Reload / Atomic Swap artifact)** và kiểm tra `index_fingerprint` đã đổi sang phiên bản mới!

```mermaid
flowchart LR
    EDIT["Sửa tệp nguồn<br/>(docs/policy.md)"] --> RE["1. Chạy lại Reindex<br/>(tạo artifact + fingerprint mới)"]
    RE --> SWAP["2. Nạp lại / Atomic Swap<br/>(API chuyển sang index mới không đứt quãng)"]
    SWAP --> VER["3. Xác minh fingerprint mới<br/>trong /health và phản hồi /ask"]
```

## 2. Nhắc lại kỷ luật vàng: Tại sao Query KHÔNG ĐƯỢC `fit` lại TF-IDF?

- Nếu mỗi câu hỏi mới tới lại gọi `fit_transform`, bộ từ vựng (`vocabulary_`) và trọng số `IDF` sẽ bị thay đổi, làm **vỡ hoàn toàn sự khớp trục giữa vector câu hỏi và ma trận chunk đã lưu trong index**!
- Đồng thời, trên đường phục vụ API, truy vấn chỉ được phép gọi `transform` (chế độ đọc thuần túy — *read-only*), vừa an toàn khi nhiều người hỏi cùng lúc vừa giữ tính tái lập 100%.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cách tạo `index_fingerprint` từ nội dung các chunk để phát hiện ngay tình trạng **stale index** (tệp nguồn đã sửa nhưng index chưa được rebuild):

```python
import hashlib


def compute_fingerprint(docs: dict[str, str]) -> str:
    h = hashlib.sha256()
    for doc_id in sorted(docs):
        h.update(f"{doc_id}:{docs[doc_id]}\n".encode("utf-8"))
    return h.hexdigest()[:12]


source_v1 = {"policy_fee": "Phí thẻ năm: 120.000đ"}
api_loaded_fingerprint = compute_fingerprint(source_v1)

# Nhân viên sửa tệp nguồn nhưng QUÊN chạy reindex!
source_v2 = {"policy_fee": "Phí thẻ năm: 150.000đ"}
disk_fingerprint = compute_fingerprint(source_v2)

print("Fingerprint API đang giữ:", api_loaded_fingerprint)
print("Fingerprint trên ổ đĩa:  ", disk_fingerprint)
print("Index có bị cũ (cần reindex + reload) không?", api_loaded_fingerprint != disk_fingerprint)
```

## 4. Tự kiểm tra

**05.03A.** Sửa file nguồn có tự đổi index đang được API giữ không?

**05.03B.** Vì sao query không được fit lại TF-IDF?

---

**Đáp án ngắn:**

- **05.03A:** **Không.** API đang phục vụ từ artifact index đã lập và nạp sẵn; sửa file nguồn chỉ có tác dụng sau khi chạy lại bước reindex và nạp lại index mới.
- **05.03B:** Vì `fit` lại theo query sẽ làm thay đổi bộ từ vựng và trọng số IDF, khiến vector query không còn nằm chung không gian với ma trận chunk trong index đã lưu (đồng thời phá tính ổn định/read-only của luồng phục vụ).

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/02-chunks-and-overlap.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/04-vector-stores-and-access.md)
