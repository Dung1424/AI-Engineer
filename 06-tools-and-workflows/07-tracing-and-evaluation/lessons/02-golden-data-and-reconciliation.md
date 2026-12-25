# Bài 07.02 — Golden fixture và đối chiếu số

## 1. Golden Fixture: Đáp số chuẩn tính độc lập để đối chiếu tự động

Làm sao chắc chắn code tính tổng báo cáo doanh số của bạn không bị sai công thức, mất dòng hay làm tròn lệch 1 xu? Ta xây một **Golden Fixture** — bộ CSV mẫu nhỏ cố định mà ta biết chắc đáp số chuẩn đã tính tay độc lập:

- Khu vực `North`: `24.00 USD`
- Khu vực `Central`: `41.95 USD`
- Khu vực `South`: `25.50 USD`
- **Tổng doanh số chuẩn (Golden Total):**
  $$24.00 + 41.95 + 25.50 = \mathbf{91.45} \text{ USD}$$

> **Kiểm tra trực tiếp ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **Trace & Đối chiếu** để nhìn bảng 3 khu vực cộng chính xác bằng `Decimal` ra `91.45 USD`!

## 2. Bẫy kiểm thử kinh điển: Hai output cùng gọi 1 công thức KHÔNG phải kiểm chứng độc lập!

Một sai lầm rất hay gặp khi viết test tự động:

```python
# SAI! Dùng chính hàm đang test (hoặc chép y hệt công thức lỗi của nó) để tạo "expected"!
# assert compute_total(rows) == compute_total(rows)
```

Nếu hàm `compute_total` bị lỗi bỏ sót dòng cuối cùng hoặc nhân nhầm thuế `10%`, cả vế trái lẫn vế phải đều sai y hệt nhau → **test vẫn báo PASS xanh lè dù kết quả sai bét!**

**Nguyên tắc kiểm chứng độc lập (Independent Reconciliation):**
1. **Golden expected value (`"91.45"`)** phải được chốt độc lập (tính tay / bảng tính riêng / hằng số cố định đã kiểm duyệt).
2. Đối chiếu **chéo hai chiều**: tổng cộng toàn bộ đơn lẻ `sum(all_orders)` phải khớp từng xu với tổng các khu vực `sum(region_totals)` AND khớp với hằng số golden `"91.45"`.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thực hiện đối chiếu chéo 3 chiều bằng `Decimal`: từng đơn lẻ vs tổng theo khu vực vs hằng số Golden `"91.45"`:

```python
from decimal import Decimal

orders = [
    {"region": "North", "amount": "24.00"},
    {"region": "Central", "amount": "20.20"},
    {"region": "Central", "amount": "21.75"},
    {"region": "South", "amount": "25.50"},
]

by_region: dict[str, Decimal] = {}
for row in orders:
    r = row["region"]
    by_region[r] = by_region.get(r, Decimal("0.00")) + Decimal(row["amount"])

total_from_orders = sum((Decimal(r["amount"]) for r in orders), Decimal("0.00"))
total_from_regions = sum(by_region.values(), Decimal("0.00"))
golden_expected = Decimal("91.45")

print("Theo khu vực:", {k: str(v) for k, v in by_region.items()})
print(f"Tổng đơn={total_from_orders} | Tổng khu vực={total_from_regions} | Golden={golden_expected}")
assert total_from_orders == total_from_regions == golden_expected
print("ĐỐI CHIẾU THÀNH CÔNG 100%!")
```

## 4. Tự kiểm tra

**07.02A.** 24.00+41.95+25.50 bằng bao nhiêu?

**07.02B.** Hai output cùng công thức có đủ kiểm chứng độc lập không?

---

**Đáp án ngắn:**

- **07.02A:** **`91.45`**.
- **07.02B:** **Không.** Nếu hai đầu ra được tính từ cùng một công thức/đoạn code, lỗi sai bên trong công thức sẽ lặp lại giống hệt nhau ở cả hai phía; cần đối chiếu với đáp số golden độc lập (tính tay / cách tính độc lập khác).

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/01-events-and-audit.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/03-fault-injection.md)
