# Bài 04.02 — Xác suất có điều kiện: đổi nhóm ở mẫu số

> **Thử kéo thanh trượt ở khung Mô phỏng phía trên** để nhìn trực quan sự khác nhau giữa **Precision** (`P(Thật | Cảnh báo)`) và **Recall** (`P(Cảnh báo | Thật)`)!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Ký hiệu `P(A | B)` đọc là **"xác suất của A khi đã biết chắc B xảy ra"**. Điểm cốt lõi duy nhất cần nhớ: **biết thêm `B` nghĩa là thu hẹp mẫu số xuống chỉ còn nhóm `B`!**

$$
P(A \mid B) = \frac{P(A \cap B)}{P(B)} \qquad (P(B) > 0)
$$

- **Trong đánh giá mô hình AI (Precision vs Recall):** Đây chính là hai chiều đảo ngược của xác suất có điều kiện!

## 2. Nhìn bảng 100 email là hiểu ngay vì sao không được đảo chỗ A và B

Giả sử có `100` email (`60` spam thật, `40` thư thường), bộ lọc gắn cờ `50` email (`40` spam thật + `10` báo nhầm):

| | Bị cảnh báo (`50`) | Không cảnh báo (`50`) | Tổng hàng |
| --- | ---: | ---: | ---: |
| **Spam thật (`60`)** | **40** *(TP)* | 20 *(FN — bỏ sót)* | **60** |
| **Thư thường (`40`)** | **10** *(FP — báo nhầm)* | 30 *(TN)* | **40** |
| **Tổng cột** | **50** | **50** | **100** |

So sánh hai câu hỏi tưởng giống nhau nhưng **khác hẳn mẫu số**:
- **`P(Spam | Cảnh báo)` (Precision):** Trong `50` thư bị cảnh báo, có bao nhiêu spam thật? → **`40 / 50 = 80%`** (chỉ nhìn cột 1!).
- **`P(Cảnh báo | Spam)` (Recall):** Trong `60` spam thật, bắt được bao nhiêu? → **`40 / 60 ≈ 66.7%`** (chỉ nhìn hàng 1!).

## 3. Chạy thử ngay bằng Python

```python
tp, fp, fn, tn = 40, 10, 20, 30
p_spam_given_alert = tp / (tp + fp)   # Precision: mẫu số = tổng cảnh báo
p_alert_given_spam = tp / (tp + fn)   # Recall:    mẫu số = tổng spam thật

print(f"Precision = P(Spam | Cảnh báo) = {tp}/{tp+fp} = {p_spam_given_alert:.1%}")
print(f"Recall    = P(Cảnh báo | Spam) = {tp}/{tp+fn} = {p_alert_given_spam:.1%}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Đánh tráo Precision với Recall:** Nói *"model bắt đúng 90% ca té ngã"* (`Recall = 90%`) **không có nghĩa** *"90% chuông báo động là té ngã thật"* (`Precision`) — bài Bayes kế tiếp sẽ chứng minh sự khác biệt khổng lồ này!
- **Mẫu số `P(B) = 0`:** Khi chưa phát cảnh báo nào (`tp + fp == 0`), Precision không xác định — không tự gán bừa bằng `0` hay `100%`.

## Tự làm

**04.02A.** Trong `20` thư bị cảnh báo có `15` spam. Tính `P(spam | cảnh báo)`. Có suy ra `P(cảnh báo | spam)` chỉ từ hai số đó được không?

**04.02B.** Xúc xắc cân bằng, biết số ra lớn hơn `3`. Xác suất số chẵn là bao nhiêu?

> **Mẹo kiểm nhanh:** Câu A: muốn biết `P(cảnh báo | spam)` cần biết thêm tổng số spam thật (kể cả số bị bỏ sót!); câu B: nhóm mẫu số thu hẹp còn `{4, 5, 6}` (3 mặt), trong đó `{4, 6}` chẵn.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Khoanh đúng mẫu số trước khi chia và phân biệt rạch ròi `P(A|B)` (Precision) với `P(B|A)` (Recall).

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/01-events-and-counting.md) · [Bài tiếp](../../04-probability/lessons/03-bayes-rule.md)
