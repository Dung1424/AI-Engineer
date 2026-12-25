# Bài 07.03 — Chạy train rồi đọc đúng các lần cập nhật

## 1. Chạy lệnh `digit-dl-train` hoạt động độc lập hoàn toàn với API

Từ thư mục `04-deep-learning/`, bạn chạy:

```bash
digit-dl-train
```

**Lưu ý kiến trúc quan trọng:** Lệnh huấn luyện `digit-dl-train` là một **tiến trình offline độc lập** — nó **KHÔNG hề cần API (`uvicorn`) đang chạy!** Ngược lại, API mới là bên cần đọc artifact đầu ra do lệnh train tạo ra trong `outputs/digit-capstone/`.

```mermaid
flowchart LR
    T["1. Chạy offline:<br/>digit-dl-train<br/>(không cần server API)"] --> OUT["2. Sinh ra đồng bộ:<br/>best_model.pt + metrics.json +<br/>history.json + error_report + split_manifest"]
    OUT --> API["3. Sau đó mới bật API:<br/>uvicorn digit_dl.api:app<br/>(chỉ đọc artifact đã chốt)"]
```

## 2. Đọc log huấn luyện và giữ nguyên kỷ luật báo cáo đồng bộ

Trong lúc `digit-dl-train` chạy qua 12 epoch, bạn sẽ thấy:
1. **Baseline Logistic Regression** chạy trước để đặt mốc đối chiếu.
2. **TinyCNN** đi qua từng epoch, in rõ `train_loss`, `val_loss`, `val_acc`, và đánh dấu thời điểm lưu **Best Validation Checkpoint**.
3. Cuối cùng, chương trình **khôi phục Best Checkpoint** đó, chấm đúng 1 lần trên tập `Test` và ghi đồng bộ toàn bộ báo cáo.

### Kỷ luật không bao giờ được phá: đổi model là phải tạo lại báo cáo mới!

Nếu sau khi xem tập `Test`, bạn thay đổi kiến trúc/siêu tham số để train ra một model mới **nhưng vẫn giữ nguyên tệp báo cáo cũ (hoặc giữ nguyên `metrics.json` cũ đi kèm `model.pt` mới)**:

- Đó là **SAI nghiêm trọng về quản trị phiên bản và kiểm chứng!**
- Cặp `artifact (weights)` và `report (metrics, errors, model_card)` phải luôn gắn chặt cùng một `run_id` / `model_version` từ **đúng một lần chạy huấn luyện**. Đồng thời, nếu việc đổi model xuất phát từ việc đã xem tập Test, cần ghi rõ trong báo cáo mới rằng tập Test đó không còn hoàn toàn độc lập nữa.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng một bảng kiểm tra tính đồng bộ giữa `model_version` trong checkpoint và trong báo cáo `metrics.json`:

```python
checkpoint_meta = {"model_version": "digit-cnn-run-02", "best_epoch": 9}
report_meta = {"model_version": "digit-cnn-run-01", "test_acc": 0.967}

if checkpoint_meta["model_version"] != report_meta["model_version"]:
    print("CẢNH BÁO KHÔNG ĐỒNG BỘ!")
    print(f"  Weights thuộc: {checkpoint_meta['model_version']}")
    print(f"  Report thuộc:  {report_meta['model_version']}")
    print("  -> Không được phát hành cho tới khi report và artifact khớp cùng 1 lần chạy!")
else:
    print("ĐẠT: Artifact và báo cáo khớp cùng một phiên bản.")
```

## 4. Tự kiểm tra

**07.03A.** Lệnh train có cần API đang chạy không?

**07.03B.** Đổi model sau khi xem test rồi giữ nguyên báo cáo cũ có đúng không?

---

**Đáp án ngắn:**

- **07.03A:** **Không.** Lệnh huấn luyện chạy offline độc lập hoàn toàn với server API; ngược lại API mới cần artifact sinh ra sau khi train xong.
- **07.03B:** **Không đúng.** Báo cáo và artifact phải luôn đồng bộ từ đúng một lần chạy huấn luyện; hơn nữa nếu đã dùng kết quả test để sửa model thì phải ghi rõ tập test không còn đánh giá độc lập hoàn toàn.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/02-project-layers.md) · [Bài tiếp](../../07-image-project/lessons/04-read-reports-and-errors.md)
