# Bài 02.01 — Thiết kế CI Pipeline (GitHub Actions) cho dự án AI

## 1. CI cho ứng dụng AI khác gì CI cho phần mềm Web thông thường?

Ngoài kiểm tra cú pháp và test logic (giống web backend), một CI Pipeline cho AI Engineer phải xử lý thêm 3 đặc thù:
1. **Không gọi LLM/Cloud API thật trong PR unit test** (vừa tốn tiền, vừa chậm, vừa flaky khi mạng chập chờn) → dùng **Mock/Fake Adapter** cho tầng hợp đồng.
2. **Không train lại model nặng hàng giờ ở mỗi commit** → dùng **smoke test 1–2 bước** hoặc checkpoint nhỏ cố định.
3. **Kiểm tra đồng bộ Schema & Tài sản (Artifact Contract):** đảm bảo preprocessing, schema Pydantic và frontend build khớp nhau 100%.

```mermaid
flowchart LR
    PR["Push / Pull Request"] --> LINT["1. Lint & Typecheck<br/>(ruff · vue-tsc / mypy)"]
    LINT --> UNIT["2. Fast Unit & Contract Tests<br/>(pytest · vitest · Mock LLM — < 30s)"]
    UNIT --> BUILD["3. Build Artifacts<br/>(vite build · docker build)"]
    BUILD -->|"Chỉ khi đổi Prompt / Model / Main"| EVAL["4. Evaluation Gate<br/>(Chấm bộ Gold & so ngưỡng tối thiểu)"]
```

> **Thử tương tác ở Phòng thí nghiệm Triển khai & MLOps bên trên:** mở tab **CI/CD Release Gate**, thử làm tụt `Faithfulness` hoặc làm hỏng `Schema Test` để thấy cổng phát hành tự động bật đỏ **CHẶN DEPLOY**!

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng một bộ quyết định CI Gate tự động kiểm tra đủ 4 tiêu chí trước khi cho phép merge/deploy:

```python
def ci_release_gate(lint_ok: bool, unit_ok: bool, recall_at_3: float, abstain_acc: float) -> tuple[bool, list[str]]:
    reasons = []
    if not lint_ok:
        reasons.append("FAIL lint/typecheck")
    if not unit_ok:
        reasons.append("FAIL unit/contract tests")
    if recall_at_3 < 0.85:
        reasons.append(f"FAIL Recall@3 ({recall_at_3:.2f} < 0.85)")
    if abstain_acc < 0.80:
        reasons.append(f"FAIL Abstention ({abstain_acc:.2f} < 0.80)")
    return (len(reasons) == 0, reasons)


print("PR #1 (đạt mọi cổng):     ", ci_release_gate(True, True, 0.92, 0.88))
print("PR #2 (tụt Abstention):   ", ci_release_gate(True, True, 0.95, 0.65))
```

## 3. Tự kiểm tra

**02.01A.** Có nên gọi API LLM thật (tốn phí, phụ thuộc mạng) trong mọi bài unit test chạy mỗi lần commit không?

**02.01B.** Thứ tự chạy `Lint → Unit Test → Build → Eval Gate` mang lại lợi ích gì về thời gian và chi phí?

---

**Đáp án ngắn:**

- **02.01A:** **Không.** Unit test ở mỗi commit cần nhanh, ổn định và không tốn phí nên phải dùng mock/adapter giả; đánh giá với model thật nên tách thành bước `Evaluation Gate` chạy khi đổi prompt/model hoặc theo lịch.
- **02.01B:** **Fail-fast** — phát hiện sớm lỗi cú pháp, lỗi kiểu dữ liệu hoặc lỗi logic trong vài giây đầu tiên mà không lãng phí phút build Docker hay chi phí token chạy Evaluation Gate.

[Mục lục phần](../README.md) · [Bài trước](../../01-packaging-and-docker/lessons/03-image-optimization-and-security.md) · [Bài tiếp](../../02-ci-cd-and-testing/lessons/02-tiered-testing-and-eval-gate.md)
