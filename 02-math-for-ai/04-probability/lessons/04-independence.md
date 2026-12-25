# Bài 04.04 — Độc lập khác với loại trừ nhau

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Rất nhiều người học nhầm hai khái niệm này thành một — nhưng thực ra chúng **gần như trái ngược nhau hoàn toàn**:

| Khái niệm | Nghĩa dễ nhớ | Ví dụ trực giác | Công thức |
| --- | --- | --- | --- |
| **Độc lập (Independent)** | Biết kết quả A **không giúp đoán thêm gì** về B | Tung đồng xu 2 lần riêng biệt (lần 1 ngửa không ảnh hưởng lần 2) | $P(A \cap B) = P(A) \cdot P(B)$ |
| **Loại trừ nhau (Mutually Exclusive)** | A và B **không thể cùng xảy ra** (biết A xảy ra → chắc chắn B = 0!) | Trong **1 lần tung**, đã ra Ngửa thì **không thể** ra Sấp | $P(A \cap B) = 0$ |

> **Kết luận dễ nhớ:** Hai biến cố có xác suất dương mà **loại trừ nhau** thì **CHẮC CHẮN KHÔNG ĐỘC LẬP** (vì biết cái này xảy ra là biết ngay xác suất cái kia tụt về `0`!).

## 2. Khi nào được nhân thẳng hai xác suất?

Công thức đúng mọi lúc là $P(A \cap B) = P(A) \cdot P(B \mid A)$. Chỉ khi độc lập mới được rút gọn thành $P(A) \cdot P(B)$.

- **Rút bi CÓ hoàn lại (độc lập):** Túi có 2 bi đỏ, 1 bi xanh → xác suất cả 2 lần đều đỏ = $\frac{2}{3} \times \frac{2}{3} = \frac{4}{9}$.
- **Rút bi KHÔNG hoàn lại (phụ thuộc):** Lần 1 đã rút 1 bi đỏ, trong túi chỉ còn 1 đỏ / 2 bi → xác suất cả 2 lần đỏ = $\frac{2}{3} \times \frac{1}{2} = \frac{1}{3}$.

## 3. Chạy thử ngay bằng Python

```python
# So sánh có hoàn lại (độc lập) vs không hoàn lại (phụ thuộc)
p_independent = (2 / 3) * (2 / 3)
p_dependent = (2 / 3) * (1 / 2)
print(f"Độc lập (có hoàn lại)   : {p_independent:.4f}")
print(f"Phụ thuộc (ko hoàn lại) : {p_dependent:.4f}")

# Xác suất ít nhất 1 lần ngửa trong 2 lần tung độc lập = 1 - P(cả 2 sấp)
p_at_least_one_head = 1 - (0.5 * 0.5)
print(f"Ít nhất 1 lần ngửa      : {p_at_least_one_head:.2f}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Giả định các lỗi hệ thống độc lập nhau:** Nếu máy chủ database sập, cả `API đăng nhập` lẫn `API thanh toán` cùng lỗi một lúc (phụ thuộc chung nguyên nhân), không thể nhân xác suất lỗi riêng lẻ để kết luận *"tỷ lệ sập cùng lúc là 1 phần triệu"*.
- **Giả định Naive Bayes:** Thuật toán Naive Bayes cố tình giả định các từ trong câu độc lập nhau để tính nhanh — vẫn chạy khá ổn trên phân loại văn bản nhưng xác suất đầu ra thường quá tự tin (`0.999` hoặc `0.001`).

## Tự làm

**04.04A.** Hai lần tung xu độc lập: xác suất ít nhất một lần ngửa bằng bao nhiêu?

**04.04B.** Trong cùng một lần tung xúc xắc, `A={1}`, `B={2}`. Chúng loại trừ nhau và có độc lập không?

> **Mẹo kiểm nhanh:** Câu A dùng biến cố bù `1 - P(cả 2 lần đều sấp)` cực nhanh; câu B đối chiếu trực tiếp bảng so sánh ở Mục 1.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rành mạch Độc lập vs Loại trừ nhau và biết khi nào phép nhân $P(A)P(B)$ bị sai do phụ thuộc điều kiện.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/03-bayes-rule.md) · [Bài tiếp](../../04-probability/lessons/05-random-variables-and-distributions.md)
