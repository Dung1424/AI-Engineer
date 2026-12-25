# Bài 06.02 — Chọn context và giữ đủ điều kiện

## 1. Phân biệt rõ `Retrieved Hits` vs `Packed Context`

Retrieval có thể trả về 10 ứng viên (`hits`), nhưng bạn chỉ có một **ngân sách ngữ cảnh (`budget`)** hữu hạn để gửi cho LLM (nhằm kiểm soát chi phí, độ trễ và tránh nhiễu).

**Greedy Context Packing** duyệt các ứng viên theo thứ tự điểm từ cao xuống thấp: đoạn nào còn vừa `budget` còn lại thì đóng gói vào `context`, đoạn nào vượt quá thì bỏ qua và thử đoạn tiếp theo.

> **Kéo thử trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Context & Abstain**, mặc định `budget = 600` với 3 đoạn có chi phí **`[400, 300, 150]`** — bạn sẽ thấy ngay hệ thống **giữ 400**, **bỏ 300** (vì `400 + 300 = 700 > 600`), **nhận 150** → tổng chi phí giữ lại đúng **`550`**!

## 2. Hai nguyên tắc đóng gói Evidence không được vi phạm

1. **Không cắt ngang giữa câu làm rơi điều kiện ngoại lệ:** Một câu *"Được gia hạn 7 ngày"* nếu bị cắt mất vế *"nếu chưa có người đặt trước"* sẽ biến thành thông tin sai lệch. Project `library_rag` giữ nguyên đơn vị chunk hợp lý và không chặt giữa chừng một chunk để cố nhét vừa budget.
2. **Model CHỈ ĐƯỢC PHÉP trích dẫn các ID nằm trong `Context` thực sự đã gửi!**
   - Giả sử đoạn `c2` có xuất hiện trong danh sách `retrieval hits`, nhưng bị bộ đóng gói loại ra vì vượt budget (không gửi vào prompt).
   - Model **TUYỆT ĐỐI KHÔNG được dẫn tùy ý `c2`**! Mọi bộ kiểm chứng hậu kỳ phải đối chiếu `citation_id in sent_context_ids` (tập ID thực sự đã đưa vào prompt), không phải tập toàn bộ kho tài liệu!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng thuật toán Greedy Packing với `budget = 600`, chi phí `[400, 300, 150]` và bộ kiểm tra citation hợp lệ:

```python
candidates = [
    {"id": "c1", "cost": 400},
    {"id": "c2", "cost": 300},
    {"id": "c3", "cost": 150},
]
budget = 600

packed_ids = []
used = 0
for item in candidates:
    if used + item["cost"] <= budget:
        packed_ids.append(item["id"])
        used += item["cost"]

print(f"Budget={budget} -> giữ các đoạn {packed_ids}, tổng chi phí = {used}")

# Kiểm tra citation: c2 nằm trong retrieval hits nhưng KHÔNG nằm trong context đã gửi!
proposed_citations = ["c1", "c2"]
invalid = [cid for cid in proposed_citations if cid not in packed_ids]
print("Citation không hợp lệ (không có trong context đã gửi):", invalid)
```

## 4. Tự kiểm tra

**06.02A.** Greedy budget600 với chi phí [400,300,150] giữ tổng bao nhiêu theo ví dụ?

**06.02B.** ID có trong retrieval nhưng không gửi trong context có được model dẫn tùy ý không?

---

**Đáp án ngắn:**

- **06.02A:** Giữ **`550`** (nhận `400`, bỏ `300` vì `400 + 300 > 600`, rồi nhận tiếp `150`).
- **06.02B:** **Không.** Model chỉ được phép trích dẫn những ID thực sự nằm trong `context` đã được gửi vào prompt cho nó đọc.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/01-offline-and-online-flows.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/03-citations-and-abstention.md)
