# Bài 07.02 — Vận hành Database & Vector DB (SQLite → PostgreSQL + pgvector) không Downtime

## 1. Khi nào dùng SQLite, khi nào lên PostgreSQL + `pgvector` hoặc Qdrant?

Đừng phức tạp hóa hạ tầng quá sớm, nhưng cũng cần biết rõ **ngưỡng chuyển đổi**:

| Giai đoạn | Lựa chọn tối ưu | Khi nào nên dùng | Giới hạn cần chú ý |
| --- | --- | --- | --- |
| **MVP / Local / 1 Server** | **SQLite (WAL mode) + NumPy/FAISS** | Dưới ~100.000 chunk, 1 node backend, cần cài đặt cực gọn | Chỉ 1 tiến trình ghi đồng thời tại 1 thời điểm; không share file qua nhiều container khác máy |
| **Production vừa (Khuyên dùng)** | **PostgreSQL + `pgvector` (HNSW)** | 100k–10M vector, nhiều container backend, cần **lọc RBAC + SQL Join + Vector trong cùng 1 transaction** | Cần tinh chỉnh `m`, `ef_construction` và RAM cho chỉ mục HNSW |
| **Quy mô rất lớn (>10M vector)** | **Qdrant / Milvus / Weaviate** | Tìm kiếm vector phân tán nhiều shard, lọc payload phức tạp độ trễ cực thấp | Phải đồng bộ dữ liệu giữa DB nghiệp vụ (Postgres) và Vector DB riêng |

## 2. Cách nâng cấp Model Embedding & Re-index KHÔNG Downtime (Blue-Green Index)

Khi bạn đổi từ model Embedding cũ (`MiniLM 384d`) sang model mới (`BGE-M3 1024d`), **TUYỆT ĐỐI KHÔNG** xóa chỉ mục cũ rồi mới bắt đầu chạy nhúng lại (khiến toàn bộ tính năng tìm kiếm chết hàng giờ!).

**Quy trình 4 bước Blue-Green Index chuẩn Production:**
1. Tạo bảng/chỉ mục mới song song: `chunks_v2` (1024d) trong khi người dùng vẫn đang tìm bình thường trên `chunks_v1` (384d).
2. Chạy worker nền backfill toàn bộ tài liệu sang `chunks_v2` (ghi lại `index_version = v2`).
3. Chạy bộ kiểm tra **Recall@k** trên `chunks_v2` xác nhận tốt hơn `chunks_v1`.
4. **Chuyển con trỏ alias nguyên tử** `active_index = v2` (mất 1 ms, **0 giây downtime**), giữ `chunks_v1` thêm 24h để rollback nếu cần rồi mới dọn!

## 3. Thực hành kiểm tra tương thích Index Manifest & chuyển con trỏ nguyên tử bằng Python

```python
class IndexAliasRegistry:
    def __init__(self):
        self.indexes = {
            "v1": {"model": "minilm-384", "dim": 384, "docs": 1200, "ready": True},
            "v2": {"model": "bge-m3-1024", "dim": 1024, "docs": 1200, "ready": True},
        }
        self.active = "v1"

    def switch_active(self, target_version, expected_dim):
        meta = self.indexes.get(target_version)
        if not meta or not meta["ready"]:
            return False, "Chỉ mục đích chưa sẵn sàng!"
        if meta["dim"] != expected_dim:
            return False, f"Lệch số chiều ({meta['dim']} != {expected_dim})"
        self.active = target_version
        return True, f"Đã chuyển nguyên tử sang {target_version} ({meta['model']})"

reg = IndexAliasRegistry()
print("Thử sai chiều:", reg.switch_active("v2", expected_dim=384))
print("Thử đúng chiều:", reg.switch_active("v2", expected_dim=1024))
print("Active hiện tại:", reg.active)
```

## 4. Liên hệ với các Repo AI

- **Repo 02 (`02-document-rag`) & Repo 05 (`05-semantic-search`):** sử dụng cơ chế **lập chỉ mục tăng dần theo phiên bản** và **chỉ công bố bản index còn khớp** để tránh người dùng đọc phải trạng thái dở dang khi tài liệu đang cập nhật.

## 5. Tự kiểm tra

**07.02A.** Vì sao **PostgreSQL + `pgvector`** thường là lựa chọn rất mạnh cho ứng dụng RAG doanh nghiệp quy mô vừa?

**07.02B.** Trình bày ngắn gọn cách đổi model Embedding từ 384 chiều sang 1024 chiều mà không làm gián đoạn dịch vụ (0 downtime).

---

**Đáp án ngắn:**

- **07.02A:** Vì gộp dữ liệu nghiệp vụ (quyền RBAC, người dùng, tài liệu) và vector tìm kiếm trong **cùng 1 cơ sở dữ liệu có ACID transaction**, không lo lệch đồng bộ giữa 2 hệ thống lưu trữ.
- **07.02B:** Tạo chỉ mục mới (`v2`, 1024d) song song với bản đang chạy (`v1`, 384d), backfill dữ liệu nền, chạy Eval kiểm chứng rồi chuyển con trỏ alias `active_index` sang `v2` trong 1 thao tác nguyên tử.
