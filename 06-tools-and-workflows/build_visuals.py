"""Vẽ đáp án doanh số và lịch backoff minh họa bằng dữ liệu cố định."""

from pathlib import Path
import os

STAGE_ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(STAGE_ROOT / ".matplotlib-cache"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    output = STAGE_ROOT / "figures"
    output.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    values = [24.00, 41.95, 25.50]
    bars = axis.bar(
        ["central", "north", "south"],
        values,
        color=["#408b91", "#4068a1", "#6e82a8"],
        width=0.55,
    )
    axis.bar_label(bars, labels=[f"{value:.2f}" for value in values], padding=7)
    axis.set_ylim(0, 52)
    axis.set_ylabel("Doanh số (USD)")
    axis.set_title(
        "Đối chiếu dữ liệu mẫu: 5 đơn, 12 sản phẩm\n24.00 + 41.95 + 25.50 = 91.45 USD",
        pad=14,
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.set_axisbelow(True)
    axis.grid(axis="y", alpha=0.15)
    figure.savefig(output / "sales-totals.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    axis.plot(
        [1, 2, 3, 4], [0.5, 1.0, 2.0, 2.0], marker="o", color="#4068a1", linewidth=2
    )
    axis.set_xticks([1, 2, 3, 4], ["1 → 2", "2 → 3", "3 → 4", "4 → 5"])
    axis.set_xlabel("Giữa hai attempts")
    axis.set_ylabel("Khoảng chờ (giây)")
    axis.set_ylim(0, 2.6)
    for x, y in zip([1, 2, 3, 4], [0.5, 1.0, 2.0, 2.0]):
        axis.annotate(
            f"{y:.1f}s", (x, y), xytext=(0, 10), textcoords="offset points", ha="center"
        )
    axis.set_title(
        "Ví dụ exponential backoff: 5 attempts, cap 2s\nMinh họa bài tự làm; core retry ngay, không sleep",
        pad=14,
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(alpha=0.15)
    figure.savefig(output / "retry-delays.png", dpi=160)
    plt.close(figure)
    print("Đã tạo hai biểu đồ trong figures/.")


if __name__ == "__main__":
    main()
