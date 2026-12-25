# Chặng 2 — Toán từ nền tảng đến mức áp dụng AI

**Bắt đầu tại [01.01 Số, đơn vị và tỷ lệ](01-algebra-and-functions/lessons/01-numbers-and-ratios.md).** Bạn có thể thử kéo ngay **6 mô phỏng Toán tương tác ở khung phía trên** để nhìn trực quan bản chất Vector, Ma trận, Bẫy Bayes, Đạo hàm, Gradient Descent & Softmax trước khi đi sâu vào từng bài!

Chặng này gồm **6 phần, 34 bài ngắn trực quan và 68 câu tự kiểm** — mỗi bài đều theo nhịp dễ học gồm **Trực giác & ứng dụng AI thật → Bảng tính tay từng bước → Khối Python chạy thử trực tiếp ngay trên App (`CodeLab`) → Cạm bẫy hay gặp → 2 câu tự kiểm có gợi ý**.

## Lộ trình 6 phần & Nối thẳng vào 12 Repo AI

| Phần | Học gì | Dùng trực tiếp ở đâu trong AI? |
| --- | --- | --- |
| [01 Đại số nền và hàm số](01-algebra-and-functions/README.md) | Tỷ lệ, biểu thức, phương trình, hàm số, lũy thừa/log (`-ln p`), tổng $\Sigma$. | Đọc chỉ số đánh giá, hiểu learning rate `1e-3`, hàm phạt Cross-Entropy & mở mọi công thức $\Sigma$. |
| [02 Đại số tuyến tính](02-linear-algebra/README.md) | Vector, Dot Product, Norm, Cosine, Ma trận batch `X @ W + b`, hệ phương trình, biến đổi tuyến tính. | Tìm kiếm ngữ nghĩa (**Repo 02 RAG, Repo 05 Search**), lớp `nn.Linear`, **Homography `3×3` đo `km/h` (Repo 12)**, lõi **Attention**. |
| [03 Thống kê](03-statistics/README.md) | Mean/Median/P95, phương sai/std, `ddof=0` vs `1`, Pearson, chuẩn hóa Z-score chống rò rỉ. | Làm mượt **trung vị tuổi (Repo 12)**, giải thích bất thường **`+4.2σ` & chống Data Leakage (Repo 09)**. |
| [04 Xác suất](04-probability/README.md) | Giao/Bù/Hợp, Precision vs Recall (`P(A\|B)`), Bẫy Bayes sự kiện hiếm, Bernoulli/Binomial/Normal, Kỳ vọng `p @ v`. | Hiểu vì sao cảnh báo té ngã/gian lận dễ bị báo nhầm nếu không lọc (**Repo 12**), ước lượng tuổi kỳ vọng. |
| [05 Đạo hàm và gradient](05-calculus/README.md) | Tốc độ thay đổi, 6 quy tắc đạo hàm lõi, **Chain Rule (Backprop)**, đạo hàm riêng, kiểm tra sai phân số. | Hiểu `loss.backward()` trong PyTorch và tự kiểm định công thức đạo hàm không bị sai dấu. |
| [06 Tối ưu và nối với ML](06-optimization-and-ml/README.md) | MAE, MSE, **Softmax + Cross-Entropy**, bước Gradient Descent, vòng huấn luyện, Train/Val/Test/Inference & Attention mini. | Tự viết vòng train bằng NumPy, hiểu nhiệt độ `Temperature` của LLM và tự tin bước sang **Chặng 3–5**. |

## Cách học hiệu quả nhất (15–20 phút mỗi bài)

1. **Kéo mô phỏng tương tác phía trên bài** (nếu bài có) trong 1 phút để nắm cảm giác trực giác bằng mắt.
2. **Đọc bảng tính tay** rồi **bấm nút Chạy thử** ngay trên khối Python trong bài để xem số chạy thật.
3. **Thử tự giải 2 câu cuối bài** theo gợi ý rồi đối chiếu tại [WORKBOOK_ANSWERS.md](WORKBOOK_ANSWERS.md).
4. Khi muốn luyện viết code tự kiểm tra theo từng phần:

```bash
cd 02-math-for-ai
python 01-algebra-and-functions/example.py
python check_exercises.py --module 01
python check_exercises.py --all
```

## Toàn cảnh Toán chạy trong một hệ thống AI

```mermaid
flowchart TD
    D["Dữ liệu có nhãn"] --> S["Chia Train/Val/Test · Fit chuẩn hóa chỉ trên Train"]
    S --> P["Forward: Ma trận X @ W + b (và Softmax nếu phân loại)"]
    P --> L["Loss: MSE / Cross-Entropy -ln(p)"]
    L --> G["Backward: Chain Rule → Gradient ∇L → Cập nhật θ − η∇L"]
    G -->|Lặp trên Train| P
    G -->|Chốt bằng Validation| T["Đánh giá độc lập 1 lần trên Test"]
    T --> M["Đóng băng tham số & Scaler"]
    N["Đầu vào mới"] --> I["Inference: chạy quy tắc cố định (không cần nhãn)"]
    M --> I
    I --> R["Dự đoán ứng dụng + Giám sát độ trôi / Bayes cảnh báo"]
```

## Tài liệu đi kèm

[Bài luyện tập tổng hợp](WORKBOOK.md), [Lời giải chi tiết](WORKBOOK_ANSWERS.md), [Bảng ký hiệu](SYMBOLS.md), [Bắt đầu từ đâu](FOUNDATIONS.md), [Tiến độ](PROGRESS.md), [Ghi chú đọc sâu](notes/README.md) và [Nguồn tham khảo](SOURCES.md).
