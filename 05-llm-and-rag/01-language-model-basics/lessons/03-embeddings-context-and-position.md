# Bài 01.03 — Embedding, vị trí và context

## 1. Biến số báo danh Token ID thành vector ngữ nghĩa

Vì Token ID chỉ là số thứ tự rời rạc, bước đầu tiên bên trong LLM là tra một **bảng Embedding** (`nn.Embedding(vocab_size, d_model)`):

- Mỗi hàng của bảng là một vector độ dài `d_model` biểu diễn cho 1 token trong từ điển.
- **Số phần tử (tham số) của bảng Embedding:**
  $$\text{Elements} = V \times d$$
  Ví dụ: từ điển `vocab_size = 100`, chiều biểu diễn `dimension = 8` → bảng có $100 \times 8 = \mathbf{800}$ phần tử!
- Tiếp theo, vì phép Attention tự nó không biết từ nào đứng trước từ nào (`"Chó cắn người"` vs `"Người cắn chó"`), mạng cộng (hoặc xoay — RoPE) thêm **thông tin vị trí (Positional Encoding)** vào từng token trước khi đi vào các khối Transformer.

```mermaid
flowchart LR
    ID["Token IDs<br/>[B, T]"] --> EMB["Tra bảng Embedding [V, d]<br/>→ [B, T, d]"]
    EMB --> POS["Cộng / Xoay Vị trí<br/>(Positional / RoPE)"]
    POS --> CTX["Chuỗi vector ngữ cảnh<br/>(tối đa Context Window)"]
```

## 2. Ranh giới cực quan trọng: Đưa tài liệu vào `Context` ≠ Cập nhật `Weights`

Khi bạn dán một chính sách thư viện mới toanh vào khung prompt (**Context Window**):

- Model **đọc tạm thời** văn bản đó trong suốt lượt tính toán (forward pass) hiện tại thông qua cơ chế Attention.
- **Nó TUYỆT ĐỐI KHÔNG tự cập nhật hay ghi nhớ vào bộ trọng số (`weights`) của LLM!**
- Hết phiên chat (hoặc nếu lượt sau bạn không gửi kèm đoạn tài liệu đó nữa), model hoàn toàn quên sạch chính sách vừa dán. Muốn model trả lời lại đúng ở lượt sau, ứng dụng phải **gửi lại đúng đoạn tài liệu liên quan vào context** (đó chính là lý do tồn tại của **RAG**!).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo bảng Embedding `100 × 8`, đếm tổng số phần tử và minh họa thao tác tra hàng (lookup) + cộng vector vị trí:

```python
import numpy as np

vocab_size, dim = 100, 8
rng = np.random.default_rng(42)
embedding_table = rng.normal(scale=0.1, size=(vocab_size, dim))
pos_table = rng.normal(scale=0.05, size=(16, dim))  # tối đa 16 vị trí

token_ids = np.array([12, 45, 7])
x_embed = embedding_table[token_ids] + pos_table[: len(token_ids)]

print(f"Bảng Embedding ({vocab_size} × {dim}) có tổng cộng: {embedding_table.size} phần tử")
print(f"Chuỗi 3 token -> tensor đầu vào Transformer shape: {x_embed.shape}")
```

## 4. Lỗi hay gặp ngoài thực tế

- **Nhồi cả cuốn sổ tay 100 trang vào Context Window dù model hỗ trợ 128k token:** Chi phí và độ trễ tăng vọt, đồng thời thông tin quan trọng nằm ở đoạn giữa dễ bị model bỏ sót (*Lost in the Middle*). Nên chỉ đóng gói đúng các đoạn cần thiết!

## 5. Tự kiểm tra

**01.03A.** Bảng vocabulary 100, dimension 8 có bao nhiêu phần tử?

**01.03B.** Đưa tài liệu mới vào context có tự cập nhật weights không?

---

**Đáp án ngắn:**

- **01.03A:** $100 \times 8 = \mathbf{800}$ phần tử.
- **01.03B:** **Không.** Context chỉ là dữ liệu đầu vào tạm thời cho lượt suy luận hiện tại; trọng số (`weights`) của model giữ nguyên không đổi trừ khi bạn chạy quá trình huấn luyện/fine-tuning.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/02-tokenization-and-ids.md) · [Bài tiếp](../../01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md)
