# Bài 02.03 — Huấn luyện một language model cực nhỏ

## 1. Cách tạo cặp `(Input, Target)` tự giám sát (Next-Token Prediction)

Điều tuyệt vời khiến LLM học được từ cả internet mà không cần người gán nhãn thủ công chính là **dịch chuỗi sang phải đúng 1 bước**:

Cho chuỗi token gốc `[2, 5, 1, 3]`:
- **Input (`x`):** lấy từ đầu tới áp chót → **`[2, 5, 1]`**
- **Target (`y`):** dịch sang phải 1 vị trí → **`[5, 1, 3]`**

Nghĩa là trong **cùng một lần forward** (nhờ Causal Mask!), mạng đồng thời luyện 3 bài toán dự đoán song song:
- Thấy `[2]` → phải đoán `5`,
- Thấy `[2, 5]` → phải đoán `1`,
- Thấy `[2, 5, 1]` → phải đoán `3`,

và dùng đúng hàm **`nn.CrossEntropyLoss()`** đã học ở Chặng 4!

## 2. Chú ý ranh giới bằng chứng của Tiny Character LM (`12,168` tham số)

Trong phần lab Chặng 5, bạn có thể huấn luyện một mô hình Transformer ký tự cực nhỏ (`12,168` tham số) trên một đoạn văn bản lặp ngắn và quan sát `loss` tụt rất đẹp từ ~3.5 xuống gần `0.1`.

**Đừng nhầm lẫn ý nghĩa của thí nghiệm này:**
- Loss tụt trên đoạn văn bản lặp **CHỈ chứng minh** cơ chế next-token training, causal mask và vòng lặp tối ưu hóa đang hoạt động đúng về mặt kỹ thuật (giống bài *overfit 1 batch* ở Chặng 4!).
- Nó **KHÔNG hề chứng minh** ta đã xây được một chatbot tốt, hiểu ngôn ngữ tổng quát hay trả lời đúng câu hỏi mới ngoài dữ liệu lặp đó!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tạo cặp `(input, target)` cho `[2, 5, 1, 3]` và đối chiếu từng bước dự đoán kế tiếp:

```python
seq = [2, 5, 1, 3]
inp = seq[:-1]
target = seq[1:]

print("Chuỗi gốc:", seq)
print("Input:    ", inp)
print("Target:   ", target)
print("\nBa bài toán dự đoán song song trong cùng 1 lượt forward:")
for i in range(len(inp)):
    print(f"  Ngữ cảnh {inp[: i + 1]} -> cần dự đoán token tiếp theo = {target[i]}")
```

## 4. Tự kiểm tra

**02.03A.** Target next-token của input [2,5,1] từ chuỗi [2,5,1,3] là gì?

**02.03B.** Loss giảm trên văn bản lặp có chứng minh chatbot tốt không?

---

**Đáp án ngắn:**

- **02.03A:** **`[5, 1, 3]`** (dịch chuỗi sang phải 1 bước so với `[2, 5, 1]`).
- **02.03B:** **Không.** Loss giảm trên văn bản lặp chỉ cho thấy mô hình đang ghi nhớ tốt đoạn văn bản đó và training loop hoạt động đúng, không chứng minh năng lực tổng quát hóa hay chất lượng chatbot ngoài thực tế.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/04-decoding-and-memory.md)
