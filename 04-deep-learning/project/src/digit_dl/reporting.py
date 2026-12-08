"""Báo cáo cho người học, không thay đổi model hoặc lựa chọn epoch."""
import csv
import json
import os
from pathlib import Path
from digit_dl.config import STAGE_ROOT

def write_reports(output_dir, report, history, splits, errors):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    (output_dir / "history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    with (output_dir / "split_manifest.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["sample_id", "split"])
        writer.writeheader()
        for split in ["train", "validation", "test"]:
            writer.writerows({"sample_id": int(index), "split": split} for index in getattr(splits, split))
    with (output_dir / "errors.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.DictWriter(stream,fieldnames=["sample_id", "actual_label", "predicted_label", "predicted_probability"])
        writer.writeheader()
        writer.writerows(errors)
    text = f"""# Model card — chữ số viết tay nhỏ

Model {report["model_version"]} dùng CNN từ đầu trên sklearn digits (1,797 ảnh xám 8×8), không dùng trọng số pretrained. Nhãn là chữ số 0–9. Tập ảnh này đi kèm scikit-learn, nguồn gốc UCI Optical Recognition of Handwritten Digits; xem SOURCES.md.

Train/validation/test: {report["sizes"]}. Epoch được chọn bằng validation loss thấp nhất: {report["selected_epoch"]}. Không refit sau lựa chọn. Test accuracy: {report["test"]["accuracy"]:.4f}, macro F1: {report["test"]["macro_f1"]:.4f}. Không dùng các số này để cam kết chất lượng trên ảnh chụp thật.

Preprocessing cố định: pixel gốc 0–16 đổi sang ảnh 0–255, ảnh xám resize 32×32 bilinear, ToTensor về [0,1], normalize mean/std 0.5. API dùng cùng luồng giải mã/biến đổi. Chữ sáng trên nền tối; model không tự cắt số từ trang giấy hoặc đảo màu theo nhu cầu.

Split ngẫu nhiên stratified chỉ đánh giá trong nguồn dữ liệu này, chưa bảo đảm độc lập theo người viết. Dữ liệu nhỏ, không đại diện ảnh điện thoại, nhiều chữ số, chữ cái hoặc nội dung ngoài miền. Softmax chưa hiệu chuẩn và không tự phát hiện ảnh ngoài miền. Không có cơ chế tự học từ request.

Checkpoint chứa state_dict và metadata cho inference; chưa có optimizer state/RNG state để tiếp tục chính xác buổi train bị ngắt. API cục bộ để học, chưa có kiểm soát lưu lượng/quyền truy cập của một triển khai thật.
"""
    (output_dir / "model_card.md").write_text(text,encoding="utf-8")

def write_plots(output_dir, history, report):
    os.environ.setdefault("MPLCONFIGDIR", str(STAGE_ROOT / ".matplotlib-cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    figure, axes = plt.subplots(1,2,figsize=(10,4),layout="constrained")
    epochs=[row["epoch"] for row in history]
    axes[0].plot(epochs,[row["train_loss"] for row in history],label="Train")
    axes[0].plot(epochs,[row["validation_loss"] for row in history],label="Validation")
    axes[0].axvline(report["selected_epoch"],color="gray",linestyle="--",label="Epoch chọn")
    axes[0].set(xlabel="Epoch",ylabel="Cross entropy trung bình",title="Lịch sử học")
    axes[0].legend()
    axes[1].plot(epochs,[row["validation_accuracy"] for row in history])
    axes[1].set(xlabel="Epoch",ylabel="Accuracy",title="Validation qua từng epoch",ylim=(0,1))
    figure.savefig(Path(output_dir)/"training_curves.png",dpi=150)
    plt.close(figure)
    figure, axis=plt.subplots(figsize=(7,6),layout="constrained")
    matrix=np.asarray(report["test"]["confusion_matrix"])
    axis.imshow(matrix,cmap="Blues")
    for row in range(10):
        for column in range(10):
            axis.text(column,row,str(matrix[row,column]),ha="center",va="center",color="white" if matrix[row,column]>matrix.max()/2 else "black",fontsize=9)
    axis.set(xticks=range(10),yticks=range(10),xlabel="Nhãn dự đoán",ylabel="Nhãn thật",title="Confusion matrix của checkpoint đã chốt")
    figure.savefig(Path(output_dir)/"test_confusion_matrix.png",dpi=150)
    plt.close(figure)
