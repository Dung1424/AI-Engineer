# Bài 02.02 — Tool result và số liệu có thể đối chiếu

## 1. Tại sao tiền tệ trong Python KHÔNG được tính bằng `float`?

Hãy thử một thí nghiệm nhỏ quen thuộc nhưng gây cực nhiều lỗi tài chính ngoài đời:
- Trong máy tính dùng hệ nhị phân (`float`), số `0.1` không biểu diễn chính xác được mà thực chất là `0.100000000000000005551115...`.
- Nếu bạn viết `Decimal(0.1)` (truyền **số `float` `0.1`**), bạn đã bê nguyên sai số nhị phân đó vào bên trong `Decimal`!
- **Cách chuẩn duy nhất cho tiền tệ:** luôn khởi tạo từ **chuỗi ký tự thập phân**: **`Decimal("0.1")`**, và giữ chuỗi định dạng tiền tệ cố định 2 chữ số lẻ (ví dụ `"41.95"`, `"91.45"`) khi lưu vào JSON!

![Tổng theo khu vực, đơn vị USD](../../figures/sales-totals.png)

## 2. Tự tính tay và đối chiếu bảng số của project

Trong bộ dữ liệu doanh số xuyên suốt Chặng 6:
- Khu vực Central gồm hai đơn `20.20` USD và `21.75` USD:
  $$20.20 + 21.75 = \mathbf{41.95} \text{ USD}$$
- Cộng đủ 3 khu vực (`North = 24.00`, `Central = 41.95`, `South = 25.50`):
  $$24.00 + 41.95 + 25.50 = \mathbf{91.45} \text{ USD}$$

**Quy tắc vàng của Tool Result:** Phép cộng tài chính phải do **code Python dùng `Decimal`** thực hiện và trả về dưới dạng cấu trúc đối chiếu được (`region_totals`, `grand_total`, `currency`, `row_count`), **tuyệt đối không để LLM tự cộng nhẩm bằng chữ!**

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tận mắt thấy sự khác biệt giữa `Decimal(0.1)` (nhiễm sai số float) vs `Decimal("0.1")` (chính xác tuyệt đối) và đối chiếu tổng `20.20 + 21.75`:

```python
from decimal import Decimal

print("SAI — Decimal(0.1) từ float: ", Decimal(0.1))
print("ĐÚNG — Decimal('0.1') từ str:", Decimal("0.1"))
print("float 0.1 + 0.2 == 0.3?      ", (0.1 + 0.2) == 0.3)
print("Decimal('0.1') + Decimal('0.2') == Decimal('0.3')?", Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))

central_total = Decimal("20.20") + Decimal("21.75")
grand_total = Decimal("24.00") + central_total + Decimal("25.50")
print(f"\nCentral: 20.20 + 21.75 = {central_total} USD")
print(f"Tổng 3 khu vực:          {grand_total} USD")
```

## 4. Tự kiểm tra

**02.02A.** Nên dùng Decimal("0.1") hay Decimal(0.1) để bắt đầu từ giá chữ số thập phân đã biết?

**02.02B.** 20.20+21.75 bằng bao nhiêu?

---

**Đáp án ngắn:**

- **02.02A:** Nên dùng **`Decimal("0.1")`** (từ chuỗi) để giữ đúng giá trị thập phân chính xác, tránh mang sai số biểu diễn nhị phân của `float` vào `Decimal(0.1)`.
- **02.02B:** **`41.95`**.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/01-input-schemas.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md)
