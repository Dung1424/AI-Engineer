"""Dựng lại các hình toán chính xác dùng trong bài đọc."""

import os
from pathlib import Path

STAGE = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(STAGE / ".matplotlib-cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TEAL = "#167C72"
ORANGE = "#C48031"
TEXT = "#253B42"


def plot_derivative(output):
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    domain = np.linspace(2.5, 4.2, 200)
    axes[0].plot(domain, domain ** 2, color=TEAL, linewidth=2, label="Hàm f(x) = x²")
    axes[0].plot(domain, 9 + 7 * (domain - 3), color="#506C8E", linestyle="--", label="Qua x=3 và x=4: độ dốc 7")
    axes[0].plot(domain, 9 + 6 * (domain - 3), color=ORANGE, label="Tiếp tuyến tại x=3: độ dốc 6")
    axes[0].scatter([3, 4], [9, 16], color=TEAL, zorder=4)
    axes[0].set(title="Độ dốc cả đoạn và tại một điểm", xlabel="x", ylabel="f(x)", ylim=(5, 18))
    axes[0].legend(fontsize=8, loc="upper left")

    steps = np.geomspace(.001, 1, 150)
    axes[1].plot(steps, 6 + steps, color=TEAL, linewidth=2, label="Tỷ lệ thay đổi = 6 + h")
    axes[1].axhline(6, color=ORANGE, linestyle="--", label="Giới hạn khi h → 0: 6")
    axes[1].scatter([.001, .01, .1, 1], [6.001, 6.01, 6.1, 7], color=TEAL)
    axes[1].set_xscale("log")
    axes[1].set_xticks([.001, .01, .1, 1], ["0.001", "0.01", "0.1", "1"])
    axes[1].set(title="Thu nhỏ khoảng xét về x=3", xlabel="Bước h (mỗi vạch lớn gấp 10 lần)", ylabel="[f(3+h) − f(3)] / h", ylim=(5.95, 7.12))
    axes[1].legend(fontsize=8, loc="upper left")
    for axis in axes:
        axis.grid(alpha=.15)
    figure.savefig(output / "derivative.png", dpi=160)
    plt.close(figure)


def plot_bayes(output):
    figure, axis = plt.subplots(figsize=(9, 4.5), layout="constrained")
    positions = [1, 0]
    true_counts, false_counts = [450, 9], [50, 99]
    axis.barh(positions, true_counts, height=.32, color=TEAL, label="Spam được báo đúng")
    axis.barh(positions, false_counts, left=true_counts, height=.32, color=ORANGE, label="Thư thường bị báo nhầm")
    axis.text(0, 1.24, "450 báo đúng + 50 báo nhầm → 90% cảnh báo là spam", fontsize=10)
    axis.text(0, .24, "9 báo đúng + 99 báo nhầm → 8.33% cảnh báo là spam", fontsize=10)
    axis.set_yticks(positions, ["Spam chiếm 50%", "Spam chiếm 1%"])
    axis.set(title="Cùng bộ phát hiện, khác tỷ lệ spam ban đầu", xlabel="Số thư bị đánh dấu trong 1.000 thư", xlim=(0, 550), ylim=(-.65, 1.65))
    axis.text(.01, .97, "Cả hai nhóm: phát hiện 90% spam; báo nhầm 10% thư thường", transform=axis.transAxes, va="top", fontsize=9)
    axis.legend(loc="lower right", fontsize=9)
    axis.grid(axis="x", alpha=.15)
    figure.savefig(output / "bayes_base_rate.png", dpi=160)
    plt.close(figure)


def plot_landscape(output):
    x, y = np.array([0., 1., 2., 3.]), np.array([1., 3., 5., 7.])
    weight_axis = np.linspace(-.4, 3, 200)
    bias_axis = np.linspace(-.5, 2.5, 200)
    weight_grid, bias_grid = np.meshgrid(weight_axis, bias_axis)
    surface = np.mean((weight_grid[..., None] * x + bias_grid[..., None] - y) ** 2, axis=-1)
    weight, bias = 0., 0.
    path = [(weight, bias)]
    history = [float(np.mean((weight * x + bias - y) ** 2))]
    for step in range(40):
        error = weight * x + bias - y
        grad_weight, grad_bias = 2 * np.mean(error * x), 2 * np.mean(error)
        weight, bias = weight - .05 * grad_weight, bias - .05 * grad_bias
        path.append((weight, bias))
        history.append(float(np.mean((weight * x + bias - y) ** 2)))
    path = np.array(path)
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.7), layout="constrained")
    contours = axes[0].contour(weight_grid, bias_grid, surface, levels=[.05, .2, .5, 1, 2, 5, 10, 20, 30], colors="#A6B5BA", linewidths=.8)
    axes[0].clabel(contours, fontsize=8, inline=True)
    axes[0].plot(path[:, 0], path[:, 1], color=TEAL, linewidth=2, label="Các cặp tham số đã ghé qua")
    axes[0].scatter(path[[0, 1, 2, 5, 10, 20, 40], 0], path[[0, 1, 2, 5, 10, 20, 40], 1], color=TEAL, s=18)
    axes[0].scatter([2], [1], color=ORANGE, marker="*", s=100, zorder=4)
    axes[0].annotate("Bước 0: (0, 0)", xy=(0, 0), xytext=(-.2, .65), fontsize=9, arrowprops={"arrowstyle": "->", "color": TEAL})
    axes[0].annotate("Cực tiểu: (2, 1)", xy=(2, 1), xytext=(1.5, 1.9), fontsize=9, arrowprops={"arrowstyle": "->", "color": ORANGE})
    axes[0].set(title="Các vị trí trên bề mặt loss", xlabel="Tham số weight", ylabel="Tham số bias")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[1].plot(range(41), history, color=TEAL, linewidth=2)
    axes[1].scatter([0, 1], history[:2], color=TEAL, s=25)
    axes[1].set(title="Loss dọc hành trình đó", xlabel="Số bước cập nhật", ylabel="MSE trên train", ylim=(-.4, 23))
    axes[1].annotate("21 → 7.05875 sau bước đầu", xy=(1, history[1]), xytext=(6, 12), fontsize=9, arrowprops={"arrowstyle": "->", "color": TEAL})
    axes[1].grid(alpha=.15)
    figure.savefig(output / "loss_landscape.png", dpi=160)
    plt.close(figure)


def main():
    output = STAGE / "figures"
    output.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 11, "text.color": TEXT, "axes.labelcolor": TEXT,
                         "axes.spines.top": False, "axes.spines.right": False})
    figure, axis = plt.subplots(figsize=(8, 4.8), layout="constrained")
    domain = np.linspace(0, 4, 100)
    axis.plot(domain, 2 * domain + 1, color=TEAL, linewidth=2, label="Dự đoán: y_hat = 2x + 1")
    axis.scatter([2], [5], color=TEAL, s=65, zorder=4, label="Dự đoán tại x=2: 5")
    axis.scatter([2], [6], color=ORANGE, s=65, zorder=4, label="Giá trị thật tại x=2: 6")
    axis.plot([2, 2], [5, 6], linestyle="--", color=ORANGE, linewidth=2)
    axis.annotate("Sai số = 5 − 6 = −1", xy=(2, 5.5), xytext=(2.5, 4.4),
                  arrowprops={"arrowstyle": "->", "color": ORANGE}, color=ORANGE)
    axis.set(title="Hàm số tạo dự đoán, loss đo sai số", xlabel="x", ylabel="y", xlim=(0, 4.2), ylim=(0, 10))
    axis.legend(loc="upper left", fontsize=9)
    axis.grid(alpha=.2)
    figure.savefig(output / "functions_and_loss.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(6.5, 5.4), layout="constrained")
    for vector, color, label, position in [([3, 4], TEAL, "a = [3, 4]; norm = 5", (3.05, 4.15)),
                                             ([1, 2], ORANGE, "b = [1, 2]; norm = căn 5", (2.1, 1.4))]:
        axis.annotate("", xy=vector, xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": color, "lw": 2.5})
        axis.text(*position, label, fontsize=10, color=color)
    axis.set(title="Hai vector gần nhau về hướng", xlabel="Trục x", ylabel="Trục y", xlim=(-.3, 5.4), ylim=(-.3, 5.1))
    axis.set_aspect("equal")
    axis.text(.25, 4.65, "Dot product = 11\nCosine ≈ 0.983870", fontsize=11, va="top")
    axis.grid(alpha=.2)
    figure.savefig(output / "vectors.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 4.8), layout="constrained")
    domain = np.linspace(-.4, 4.2, 200)
    axis.plot(domain, (domain - 3) ** 2, color="#9BB0B8", linewidth=2, label="Loss L(w) = (w − 3)²")
    weights = [0.]
    for step in range(6):
        weights.append(weights[-1] - .15 * 2 * (weights[-1] - 3))
    losses = [(weight - 3) ** 2 for weight in weights]
    axis.scatter(weights, losses, color=TEAL, s=35, zorder=3, label="Các bước cập nhật; learning rate = 0.15")
    for start, end in zip(zip(weights, losses), zip(weights[1:], losses[1:])):
        axis.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "->", "color": TEAL, "lw": 1.4})
    axis.scatter([3], [0], marker="*", color=ORANGE, s=100, zorder=4, label="Điểm cực tiểu: w=3")
    axis.annotate("Bắt đầu tại w=0", xy=(0, 9), xytext=(.35, 9.8), arrowprops={"arrowstyle": "->", "color": TEAL})
    axis.annotate("Tiến gần w=3", xy=(weights[-1], losses[-1]), xytext=(.25, 2.6), arrowprops={"arrowstyle": "->", "color": TEAL})
    axis.set(title="Trực giác gradient descent với một tham số", xlabel="Tham số w", ylabel="Loss", xlim=(-.4, 4.2), ylim=(-.4, 11.8))
    axis.legend(loc="upper right", fontsize=9)
    axis.grid(alpha=.2)
    figure.savefig(output / "gradient_descent.png", dpi=160)
    plt.close(figure)
    plot_derivative(output)
    plot_bayes(output)
    plot_landscape(output)
    print("Đã tạo sáu hình minh họa trong:", output)


if __name__ == "__main__":
    main()
