# Bài 04.03 — Semantic embedding và cùng không gian

## 1. Tại sao cần Semantic Embedding?

TF-IDF chỉ khớp bề mặt chữ viết. **Semantic Embedding** dùng một mạng nơ-ron (như `nomic-embed-text`, `bge-m3`, `text-embedding-004`) đã huấn luyện trên hàng triệu cặp câu hỏi–đáp để nén ý nghĩa của cả câu thành một vector dày đặc (ví dụ `768` chiều):

- Hai câu khác hẳn từ khóa nhưng cùng ý nghĩa (*"Phí thẻ thành viên"* và *"Chi phí đăng ký làm hội viên"*) sẽ nằm **rất gần nhau** trong không gian vector.

## 2. Quy tắc vàng "Cùng Không Gian" (Same Vector Space)

Giả sử **Model A** (`bge-base`, `768` chiều) được dùng để lập index cho tài liệu, còn lúc truy vấn bạn lại gọi **Model B** (`nomic-embed`, cũng **`768` chiều**!) để biến câu hỏi thành vector rồi tính Cosine với index cũ.

**Cùng số chiều (`768 == 768`) HOÀN TOÀN KHÔNG ĐỦ để trộn embeddings của hai model khác nhau!**
- Mỗi model tự học một hệ trục tọa độ riêng biệt (giống như một người đo theo hệ tọa độ bản đồ Hà Nội còn người kia đo theo bản đồ Tokyo — dù cả hai đều có 2 tọa độ `(x, y)`, tính khoảng cách giữa hai hệ quy chiếu đó là hoàn toàn vô nghĩa!).

```mermaid
flowchart LR
    CH["Đổi Embedding Model<br/>(Model A → Model B)"] --> R1["1. Reindex TOÀN BỘ kho tài liệu<br/>bằng Model B"]
    CH --> R2["2. Đổi Fingerprint / Metadata<br/>của index artifact"]
    CH --> R3["3. Đo lại Recall@k, MRR và<br/>hiệu chỉnh lại ngưỡng min_score trên dev!"]
```

Do đó, **mỗi khi đổi embedding model**, bạn bắt buộc phải xem lại trọn bộ 3 thứ:
1. **Reindex toàn bộ tài liệu** để cả document và query nằm trong đúng một không gian mới.
2. **Cập nhật phiên bản/fingerprint** để API không bao giờ nạp nhầm index cũ với model mới.
3. **Chấm lại trên tập `dev` và hiệu chỉnh lại ngưỡng `min_score` / `top_k`** (vì phân phối điểm Cosine của model mới sẽ khác hẳn model cũ!).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cơ chế khóa `embedding_model_id` trong metadata index để chặn lỗi trộn nhầm hai không gian vector khác model dù cùng số chiều:

```python
index_meta = {"embedding_model": "nomic-embed-text:v1.5", "dim": 768}
query_meta = {"embedding_model": "bge-base-en:v1.5", "dim": 768}

same_dim = index_meta["dim"] == query_meta["dim"]
same_space = index_meta["embedding_model"] == query_meta["embedding_model"]

print(f"Cùng số chiều ({index_meta['dim']})? {same_dim}")
print(f"Cùng không gian embedding?       {same_space}")
if not same_space:
    print("CHẶN TRUY VẤN: Cần reindex toàn bộ tài liệu và hiệu chỉnh lại threshold trên dev!")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 05 (`projects/05-semantic-search`):** Index lưu rõ tên mô hình embedding và chiều vector trong metadata; nếu bạn đổi sang model khác trong biến môi trường, hệ thống yêu cầu chạy lại bước lập chỉ mục thay vì tính Cosine mù quáng giữa hai không gian lệch nhau.

## 5. Tự kiểm tra

**04.03A.** Cùng dimension có đủ để trộn embeddings hai model không?

**04.03B.** Đổi embedding model cần xem lại gì?

---

**Đáp án ngắn:**

- **04.03A:** **Không.** Mỗi embedding model học một hệ trục tọa độ riêng biệt; cùng số chiều vẫn không thể so sánh trực tiếp giữa hai model khác nhau.
- **04.03B:** Cần **reindex toàn bộ tài liệu** bằng model mới, cập nhật metadata/fingerprint của index, và **đánh giá lại retrieval cùng hiệu chỉnh lại ngưỡng `min_score` / `top_k` trên tập `dev`**.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/02-cosine-and-zero-vectors.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md)
