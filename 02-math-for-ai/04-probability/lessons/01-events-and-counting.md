# Bài 04.01 — Xác suất bắt đầu bằng nhóm kết quả

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Mỗi khi gặp ký hiệu xác suất `P(A)`, hãy dịch ngay về một câu hỏi đơn giản: **"Nhóm kết quả `A` chiếm bao nhiêu phần trong toàn bộ các khả năng?"**

- Xác suất luôn nằm trong đoạn **`[0, 1]`** (tương đương `0%` đến `100%`).
- **Trong AI:** Mọi mô hình phân loại (ảnh mờ/tối ở **Repo 04**, 8 cảm xúc khuôn mặt ở **Repo 12**, xác suất từng từ tiếp theo của **LLM**) đều trả ra một bảng xác suất có tổng bằng `1`.

## 2. Ba phép ghép nhóm dễ nhầm nhất: Giao, Bù và Hợp

Xét xúc xắc 6 mặt cân bằng `{1, 2, 3, 4, 5, 6}`, với `A = {2, 4, 6}` (*số chẵn*) và `B = {4, 5, 6}` (*lớn hơn 3*):

| Phép ghép | Ký hiệu | Nghĩa tiếng Việt | Kết quả cụ thể | Xác suất |
| --- | :---: | --- | --- | ---: |
| **Giao (VÀ)** | $A \cap B$ | Thuộc **cả A lẫn B** | `{4, 6}` | `2/6 = 1/3` |
| **Bù (KHÔNG)** | $A^c$ | **Không** thuộc A | `{1, 3, 5}` | `1 - 3/6 = 1/2` |
| **Hợp (HOẶC)** | $A \cup B$ | Thuộc A, hoặc B, **hoặc cả hai** | `{2, 4, 5, 6}` | `3/6 + 3/6 - 2/6 = 4/6` |

> **Tại sao phép Hợp phải trừ đi phần Giao?** Vì khi cộng riêng `A` (`3` mặt) và `B` (`3` mặt), hai mặt `{4, 6}` đã bị **đếm lặp 2 lần**!

$$
P(A \cup B) = P(A) + P(B) - P(A \cap B)
$$

## 3. Chạy thử ngay bằng Python

```python
# Ví dụ thực tế: 100 ảnh kiểm duyệt chất lượng (Repo 04)
total = 100
blurry = 20
dark = 15
both = 5

blurry_or_dark = blurry + dark - both  # Trừ phần đếm trùng!
clean = total - blurry_or_dark
print(f"Ảnh mờ hoặc tối: {blurry_or_dark}/{total} ({blurry_or_dark/total:.0%})")
print(f"Ảnh đạt chuẩn  : {clean}/{total} ({clean/total:.0%})")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Cộng thẳng số lỗi từng loại thành tổng bản ghi lỗi:** Một ảnh có thể *vừa mờ vừa tối*, một câu có thể *vừa chứa PII vừa có Prompt Injection* — luôn trừ phần giao (hoặc dùng `set` gom `id` duy nhất).
- **Mặc định mọi khả năng đều đồng xác suất:** Chỉ chia `số trường hợp / tổng số mặt` khi biết chắc xúc xắc cân bằng.

## Tự làm

**04.01A.** Xúc xắc cân bằng: tính `P(ra số ≤ 2)` và xác suất biến cố bù.

**04.01B.** Có 100 ảnh, 20 mờ, 15 tối, 5 vừa mờ vừa tối. Bao nhiêu ảnh mờ hoặc tối?

> **Mẹo kiểm nhanh:** Câu A: `{1, 2}` chiếm `2/6 = 1/3`, bù là `1 - 1/3`; câu B áp công thức `20 + 15 - 5`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt đúng Giao / Bù / Hợp và không bao giờ đếm trùng khi thống kê nhiều loại lỗi trên cùng tập dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/05-standardization.md) · [Bài tiếp](../../04-probability/lessons/02-conditional-probability.md)
