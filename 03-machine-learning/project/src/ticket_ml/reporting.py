"""Ghi báo cáo và hình đối chiếu, tách khỏi việc fit model."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ticket_ml.config import STAGE_ROOT


def write_reports(output: Path, report: dict, errors: pd.DataFrame, slices: pd.DataFrame, manifest: pd.DataFrame):
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    errors.to_csv(output / "errors.csv", index=False)
    slices.to_csv(output / "slice_metrics.csv", index=False)
    manifest.to_csv(output / "split_manifest.csv", index=False)
    card = f"""# Model card — dự báo ticket cần theo dõi

Phiên bản: {report['model_version']}. Dữ liệu do project tự tạo, không phải ticket khách hàng thật.

## Mục tiêu và thời điểm dự đoán

Dự báo needs_follow_up từ thông tin đã có lúc tạo ticket. Nhãn là kết quả giả lập có ngẫu nhiên nên các đặc trưng không xác định nhãn hoàn toàn.

## Cách học và lựa chọn

Chọn họ model và siêu tham số bằng CV trên train, metric average precision. Chọn ngưỡng theo F1 trên validation, hòa điểm ưu tiên precision rồi ngưỡng cao hơn. Giữ nguyên model train và ngưỡng khi đánh giá test; không refit train+validation sau khi chọn ngưỡng.

Model chọn: {report['selected_model']}. Ngưỡng: {report['threshold']:.3f}.

## Kết quả minh họa

Test AP={report['test']['average_precision']:.4f}, F1={report['test']['f1']:.4f}, precision={report['test']['precision']:.4f}, recall={report['test']['recall']:.4f}. Baseline prior có AP={report['baseline_test']['average_precision']:.4f}; ngưỡng baseline được chọn riêng trên validation.

## Phạm vi và giới hạn

Metric chỉ phản ánh dữ liệu giả lập và cách chia IID này. Chưa kiểm chứng với ticket thật, nhóm người dùng, thay đổi thời gian hoặc điểm xác suất đã hiệu chuẩn. Không dùng điểm số này như cam kết từng ticket đúng. Cần bộ dữ liệu, nhãn, tiêu chí vận hành và đánh giá phù hợp trước khi áp dụng thật.

API chỉ cung cấp dự đoán; không tự tạo tác vụ theo dõi hoặc cập nhật trọng số. Khi có nhãn mới, ghép đúng ticket/phiên bản để đánh giá và thiết kế lần fit mới nếu cần.
"""
    (output / "model_card.md").write_text(card, encoding="utf-8")


def write_plots(output: Path, report: dict):
    os.environ.setdefault("MPLCONFIGDIR", str(STAGE_ROOT / ".matplotlib-cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    choices = report["validation_thresholds"]
    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for metric, label in [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1")]:
        axis.plot([row["threshold"] for row in choices], [row[metric] for row in choices], marker="o", label=label)
    axis.axvline(report["threshold"], color="#444444", linestyle="--", label="Ngưỡng được chọn")
    axis.set(title="Chọn ngưỡng chỉ trên validation", xlabel="Ngưỡng quyết định", ylabel="Điểm", ylim=(0, 1.05))
    axis.legend()
    axis.grid(alpha=.2)
    figure.savefig(output / "validation_thresholds.png", dpi=150)
    plt.close(figure)
    matrix = np.array(report["test"]["confusion_matrix"])
    figure, axis = plt.subplots(figsize=(5, 4.5), layout="constrained")
    axis.imshow(matrix, cmap="Blues")
    for row in range(2):
        for column in range(2):
            axis.text(column, row, str(matrix[row, column]), ha="center", va="center", fontsize=16,
                      color="white" if matrix[row, column] > matrix.max() / 2 else "black")
    axis.set(title="Confusion matrix trên test", xlabel="Nhãn dự đoán", ylabel="Nhãn thật",
             xticks=[0, 1], yticks=[0, 1], xticklabels=["0: không", "1: cần"], yticklabels=["0: không", "1: cần"])
    figure.savefig(output / "test_confusion_matrix.png", dpi=150)
    plt.close(figure)
