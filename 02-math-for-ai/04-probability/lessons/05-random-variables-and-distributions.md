# Bài 04.05 — Biến ngẫu nhiên và phân phối: xác suất rải trên các giá trị

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một **biến ngẫu nhiên $X$** chỉ là cách đổi kết quả sự kiện sang con số để máy tính xử lý (ví dụ: *spam = 1, thường = 0*), còn **phân phối xác suất** là bản đồ cho biết xác suất rải lên từng giá trị như thế nào.

Trong AI, chỉ cần nắm chắc **3 họ phân phối quen thuộc nhất**:

| Phân phối | Mô tả tình huống gì? | Tham số | Ví dụ thực tế trong AI |
| --- | --- | --- | --- |
| **Bernoulli** | 1 phép thử **Đúng (1) / Sai (0)** | Xác suất thành công $p$ | Phân loại nhị phân (spam/không spam, gian lận/bình thường) |
| **Binomial** | Đếm **số lần thành công $k$** trong $n$ lần thử độc lập | Số lần $n$ và $p$ | Số request thành công trong 100 lần gọi API |
| **Normal (Chuẩn)** | Đại lượng **liên tục** hình chuông | Trung bình $\mu$, độ rộng $\sigma$ | Khởi tạo trọng số Mạng Neural, nhiễu đo lường, phân bố Z-score |

## 2. Công thức Binomial & Ý nghĩa đường mật độ liên tục

1. **Binomial:** Trong $n$ phép thử độc lập cùng xác suất $p$, xác suất có đúng $k$ lần thành công là:

$$
P(X = k) = C(n, k)\, p^k (1 - p)^{n - k}, \qquad C(n, k) = \frac{n!}{k!(n-k)!}
$$

Ví dụ tung 3 đồng xu cân bằng ($n=3, p=0.5$), để có đúng 2 mặt ngửa có $C(3,2)=3$ cách (`NNS`, `NSN`, `SNN`), mỗi cách xác suất $0.5^3 = 0.125$ → tổng = **$0.375$**.

2. **Khác biệt lớn của biến liên tục (Phân phối Chuẩn):**
   - Chiều cao đường cong tại một điểm gọi là **mật độ (PDF)** — **KHÔNG phải xác suất tại điểm đó** (thậm chí mật độ có thể lớn hơn `1` nếu đường chuông rất hẹp!).
   - Xác suất của biến liên tục chỉ đo trên một **khoảng** $[a, b]$ bằng **diện tích dưới đường cong** trên khoảng đó.

## 3. Chạy thử ngay bằng Python

```python
import math

def binomial_pmf(n: int, k: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))

print("Tung 3 xu cân bằng, đúng 2 ngửa:", binomial_pmf(3, 2, 0.5))
for k in range(4):
    print(f"  n=3, p=0.2 -> P(X={k}) = {binomial_pmf(3, k, 0.2):.4f}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Đọc mật độ PDF `0.4` thành "xác suất 40%":** Sai hoàn toàn! Với biến liên tục, xác suất tại đúng 1 điểm chính xác $P(X = 2.000000\dots) = 0$; chỉ có xác suất trên khoảng như $P(1.9 \le X \le 2.1)$.
- **Mặc định mọi dữ liệu đều theo phân phối Chuẩn:** Độ trễ API hay doanh thu khách hàng thường **lệch đuôi phải rất dài**, không phải hình chuông đối xứng!

## Tự làm

**04.05A.** Ba phép thử độc lập `p=0.2`: tính xác suất đúng hai thành công.

**04.05B.** Một đồ thị mật độ có chiều cao `0.4` tại `x=2`. Có thể kết luận `P(X=2)=40%` không?

> **Mẹo kiểm nhanh:** Câu A tính `C(3,2) × 0.2² × 0.8¹` (rồi bấm **Chạy thử** khối code trên để đối chiếu!); câu B nhớ phân biệt **mật độ tại điểm** với **diện tích trên khoảng**.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn đúng phân phối Bernoulli / Binomial / Normal theo bản chất bài toán và không bao giờ nhầm mật độ PDF với xác suất.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/04-independence.md) · [Bài tiếp](../../04-probability/lessons/06-expectation-and-variance.md)
