# Bài 02.02 — Causal mask và Transformer block

## Không nhìn tương lai khi học token tiếp theo

Trong chuỗi ba vị trí, hàng đầu chỉ được nhìn cột đầu; hàng hai nhìn hai cột đầu; hàng ba nhìn cả ba. Causal mask chặn phần tương lai trước softmax. Lab đặt score bị chặn bằng −∞ để trọng số bằng 0.

Tiny LM dùng TransformerEncoder với mask causal. Tên class không thay việc kiểm tra mục tiêu và mask. Theo API lớp này, bool True là vị trí bị chặn; không áp quy ước đó cho mọi hàm attention khác mà chưa tra giao ước.

## Block có nhiều thành phần

Multi-head dùng nhiều phép chiếu/head rồi kết hợp; feed-forward biến đổi biểu diễn; residual và normalization hỗ trợ luồng tính/học. Còn cần thông tin vị trí. Một phép attention nhỏ chưa là toàn bộ Transformer.

Cấu hình tiny LM d_model=32, bốn head nên dimension/head=8. Chưa cần thuộc mọi biến thể LLM lớn để theo shape của ví dụ này.

## Kiểm tra cơ chế

Trong eval, thay token cuối rồi so logits các vị trí trước. Nếu mask đúng, token tương lai không được làm logits trước đổi qua attention. Đó là kiểm tra đường tính, chưa là đánh giá chất lượng ngôn ngữ.

## Tự làm

**02.02A.** Vị trí thứ hai được nhìn vị trí nào trong chuỗi causal ba token?

**02.02B.** 32 chiều chia đều bốn head được bao nhiêu/head?

[Lời giải theo mã 02.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích được mask và vai trò từng thành phần chính của block.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/01-attention-by-hand.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/03-next-token-training.md)
