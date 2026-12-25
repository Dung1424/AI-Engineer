# Bài 08.03 — Test để biết các lớp nối đúng với nhau

## 1. Tại sao kiểm tra mỗi `assert response.status_code == 200` là QUÁ YẾU?

Một API có thể trả `HTTP 200` rất đẹp trong khi bên trong bị **sai nghiêm trọng**:
- Trả về `NaN`, thiếu trường `model_version`, tổng xác suất không bằng `1`,
- Tiền xử lý trong API bị lệch so với lúc train khiến kết quả online khác hẳn dự đoán offline,
- Hoặc thậm chí đang hardcode trả luôn chữ số `"0"` cho mọi bức ảnh!

Do đó, bộ kiểm thử tự động (`python -m pytest project/tests -q`) của một dịch vụ Deep Learning chuyên nghiệp phải kiểm tra đủ **4 tầng**:

| Tầng test | Kiểm tra điều gì? |
| --- | --- |
| **1. Unit test tiền xử lý & model** | Shape tensor đầu ra `[N, 1, 8, 8]`, `logits` shape `[N, 10]`, không `NaN/inf` |
| **2. Consistency test (Offline ↔ HTTP)** | Cùng một bức ảnh: kết quả gọi trực tiếp `service/model` offline phải **khớp sát nút** với JSON trả về từ `POST /predict` |
| **3. Contract & Error test** | Upload ảnh hợp lệ ra `200` đủ schema; upload tệp text giả `.png` hoặc tệp rỗng phải ra `400/422` (không `500`) |
| **4. Smoke test huấn luyện nhanh** | Chạy 1–2 epoch trên tập con rất nhỏ để xác nhận luồng train + export + reload không bị gãy |

## 2. Tại sao KHÔNG bắt mọi bài test tự động phải train 12 epoch và khớp từng chữ số accuracy?

Nếu bạn viết unit test bắt CI mỗi lần commit đều phải train đủ 12 epoch và `assert test_acc == 0.967`:
1. **Quá chậm:** làm chậm toàn bộ quy trình phát triển (CI chạy hàng chục phút thay vì vài giây).
2. **Dễ vỡ ngẫu nhiên (flaky test):** như đã học ở Bài 04.05, chỉ cần đổi máy (CPU Mac vs CI Linux) hoặc nâng cấp phiên bản PyTorch nhỏ là accuracy có thể nhích từ `0.967` sang `0.964` khiến test báo đỏ dù code hoàn toàn đúng!

**Giải pháp chuẩn công nghiệp:** Tách rõ:
- **Unit / Integration test (chạy nhanh trong CI vài giây):** dùng checkpoint mẫu hoặc train 1–2 bước nhanh, kiểm tra shape, contract, error handling và khớp offline–online.
- **Evaluation job (chạy định kỳ hoặc khi đổi model/data):** train đầy đủ, chấm Validation/Test và kiểm tra chất lượng theo **ngưỡng tối thiểu hợp lý** (ví dụ `val_acc >= 0.90` thay vì ép cứng bằng đúng 1 con số cố định).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa một bài kiểm tra Consistency offline vs online chuẩn xác với sai số dung sai `1e-6`:

```python
import numpy as np


def check_offline_online_consistency(offline_probs: np.ndarray, online_probs: np.ndarray, tol: float = 1e-6) -> None:
    assert offline_probs.shape == online_probs.shape == (10,), "Sai số lượng lớp!"
    assert np.isfinite(online_probs).all(), "Kết quả chứa NaN/inf!"
    assert abs(float(online_probs.sum()) - 1.0) < 1e-5, "Tổng xác suất lệch 1.0!"
    max_diff = float(np.max(np.abs(offline_probs - online_probs)))
    assert max_diff < tol, f"Lệch offline vs online quá lớn: {max_diff}"
    assert int(offline_probs.argmax()) == int(online_probs.argmax()), "Lệch nhãn dự đoán!"
    print(f"PASS consistency test! Sai lệch lớn nhất = {max_diff:.2e}, nhãn khớp = {int(online_probs.argmax())}")


p_off = np.array([0.01, 0.02, 0.01, 0.88, 0.01, 0.02, 0.01, 0.01, 0.02, 0.01])
p_on = p_off + np.array([0.0, 0.0, 0.0, -1e-7, 1e-7, 0.0, 0.0, 0.0, 0.0, 0.0])
check_offline_online_consistency(p_off, p_on)
```

## 4. Tự kiểm tra

**08.03A.** Vì sao so API chỉ bằng status 200 chưa đủ?

**08.03B.** Có nên bắt mọi test train 12 epoch và đạt đúng accuracy của một lần chạy không?

---

**Đáp án ngắn:**

- **08.03A:** Vì `status 200` không kiểm tra được nội dung JSON có hợp lệ không, có khớp với dự đoán offline không, có lệch preprocessing hay trả giá trị rác/hardcode không.
- **08.03B:** **Không.** Làm vậy vừa khiến bộ test chạy rất chậm vừa cực kỳ dễ vỡ (flaky) khi đổi phần cứng/backend/phiên bản thư viện; nên tách riêng fast unit/integration tests với quy trình đánh giá chất lượng đầy đủ theo ngưỡng hợp lý.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/02-input-errors-and-limits.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/04-completion-project.md)
