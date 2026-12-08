# Bài 02.01 — Attention: tự tính Q, K, V

## Công thức và ý nghĩa

Một head tính softmax(QKᵀ/√d_k)V. Query so với các key để có trọng số kết hợp value. Trong self-attention, Q/K/V thường tạo từ biểu diễn cùng chuỗi qua phép chiếu được học; không phải ba database bên ngoài.

Lấy q=[1,0], k1=[1,0], k2=[0,1], dimension=2. Dot scores [1,0], chia √2 thành [0.7071,0]. Softmax cho khoảng [0.6698,0.3302]. Với v1=[10,0],v2=[0,20], output khoảng [6.698,6.605].

![Trọng số cho hai value và ma trận causal ba vị trí](../../figures/attention-and-mask.png)

Nửa trái là đúng query đang tính. Nửa phải là ví dụ ba vị trí riêng để thấy trọng số tương lai bằng 0; cơ chế mask được học ở bài tiếp.

## Đây là phép trộn

Output có thể không bằng nguyên một value nào. Trọng số phụ thuộc query/keys và những phép biến đổi trước đó. Attention weight cao không tự là chứng minh một thông tin đúng hoặc giải thích nhân quả đầy đủ.

Lab in trọng số, tổng hàng gần 1 và output để đối chiếu. Nếu softmax sai trục, số vẫn có thể hữu hạn nhưng ý nghĩa sai. Bắt đầu hai chiều vị trí-query/vị trí-key trước khi thêm batch/head.

## Nối với retrieval

Embedding retrieval tìm tài liệu bên ngoài model, còn self-attention là phép tính trong mạng. Cùng dùng dot/softmax trong vài cách thiết kế không có nghĩa hai quy trình là một. Chỉ rõ “vector nào so với vector nào” khi đọc sơ đồ.

## Tự làm

**02.01A.** Hai attention scores bằng 0 cho trọng số nào?

**02.01B.** Attention weight cao có xác nhận sự thật không?

[Lời giải theo mã 02.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được scores, scale, softmax và tổng có trọng số.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md)
