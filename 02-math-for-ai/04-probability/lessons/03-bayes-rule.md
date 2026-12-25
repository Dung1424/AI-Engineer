# Bài 04.03 — Bayes: đảo điều kiện bằng các dữ kiện đủ

> **Hãy kéo thanh trượt `Tỷ lệ thật ban đầu (Prior)` ở khung Mô phỏng phía trên từ `50%` xuống `1%`** — nhìn lưới 100 ô đổi màu cam (báo nhầm) tràn ngập là bạn hiểu Định lý Bayes cả đời!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Định lý Bayes** giúp bạn trả lời câu hỏi quan trọng nhất khi vận hành hệ thống cảnh báo AI:
> *"Khi chuông AI vừa kêu, khả năng nó là sự cố THẬT (chứ không phải báo nhầm) là bao nhiêu phần trăm?"*

$$
P(A \mid B) = \frac{P(B \mid A) \cdot P(A)}{P(B)}
$$

- **$P(A)$ (Prior):** Tỷ lệ sự cố thật xảy ra trong thực tế (ví dụ: chỉ `1%` số khung hình có người té ngã hoặc chỉ `1%` giao dịch là gian lận).
- **$P(B \mid A)$ (Recall / Độ nhạy):** Nếu thật sự có sự cố, AI bắt được bao nhiêu %.
- **$P(B)$:** Tổng tỷ lệ chuông kêu = **(Bắt đúng từ nhóm thật) + (Báo nhầm từ nhóm bình thường)**.

## 2. Nghịch lý sự kiện hiếm: Model "90%" nhưng 91.7% cảnh báo là nhầm!

Giả sử bộ phát hiện của bạn rất tốt: bắt đúng **`90%`** spam và chỉ báo nhầm **`10%`** thư thường. Nhưng trong thực tế chỉ có **`1%` email là spam** (`10` spam, `990` thư thường trên `1.000` thư):

```mermaid
flowchart TD
    ALL["1.000 Email"] --> SP["10 Spam thật (Prior 1%)"]
    ALL --> OK["990 Thư thường (99%)"]
    SP -->|"Bắt đúng 90%"| TP["9 Cảnh báo ĐÚNG (TP)"]
    OK -->|"Báo nhầm 10%"| FP["99 Cảnh báo NHẦM (FP)"]
    TP --> POST["Tổng 108 cảnh báo → Chỉ 9/108 = 8.33% là spam thật!"]
    FP --> POST
```

**Bài học sống còn cho AI Engineer:** Chính vì nghịch lý Bayes này mà ở **Repo 12 (Mây Vision)**, ta không bao giờ báo động ngay ở 1 khung hình lẻ mà phải lọc thêm **Dwell Time liên tục** + **ngưỡng tin cậy** để kéo `FPR` xuống thật sát `0%`!

## 3. Chạy thử ngay bằng Python

```python
def bayes_posterior(prior: float, recall: float, fpr: float) -> float:
    p_alert_and_true = recall * prior
    p_alert_total = p_alert_and_true + fpr * (1.0 - prior)
    return p_alert_and_true / p_alert_total

for prior in [0.50, 0.10, 0.01]:
    post = bayes_posterior(prior=prior, recall=0.90, fpr=0.10)
    print(f"Prior = {prior:5.1%} | Recall=90%, FPR=10%  =>  P(Thật | Cảnh báo) = {post:5.1%}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Quên tỷ lệ nền (Base Rate Neglect):** Đem model thử trên bộ test cân bằng `50/50` thấy Precision `90%`, nhưng khi chạy ngoài đời thực (tỷ lệ sự cố `1%`) bị vỡ trận vì bão cảnh báo nhầm (`8.3%`).
- **Đoán bừa Posterior khi thiếu 1 trong 3 dữ kiện:** Bắt buộc phải có đủ cả `Prior`, `Recall` và `FPR`.

## Tự làm

**04.03A.** `Prior=0.5`, tỷ lệ phát hiện `=0.9`, báo nhầm `=0.1`. Tính posterior sau cảnh báo.

**04.03B.** Với cùng bộ phát hiện nhưng `prior=0.01`, lập số đếm trên `1,000` phần tử và tính posterior.

> **Mẹo kiểm nhanh:** Bạn có thể tự tính tay bằng sơ đồ 1.000 phần tử rồi kéo thanh trượt ở khung Mô phỏng phía trên để kiểm chứng ngay!

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được Posterior bằng cả bảng đếm 1.000 mẫu lẫn công thức Bayes và giải thích rõ vì sao sự kiện hiếm dễ gây bão báo động nhầm.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/02-conditional-probability.md) · [Bài tiếp](../../04-probability/lessons/04-independence.md)
