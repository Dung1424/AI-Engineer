"""Vẽ các ví dụ số trong bài; không phụ thuộc model hoặc dữ liệu khách hàng."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.matplotlib-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    output = ROOT / 'figures'
    output.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'figure.facecolor': '#ffffff', 'axes.facecolor': '#f7f9fc'})
    blue, orange, red, green = '#245ca5', '#d88322', '#bc3443', '#2a7b58'
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.7), layout='constrained')
    line_x = np.linspace(.5, 4.5, 50)
    axes[0].plot(line_x, 2 * line_x + 1, color=blue, label='Đường học được: 2x + 1')
    axes[0].scatter([1, 2, 3], [3, 5, 7], s=65, color=blue, label='Ba mẫu dùng để fit', zorder=3)
    axes[0].scatter([4], [9], s=95, marker='*', color=orange, label='Dự đoán mới: (4, 9)', zorder=3)
    axes[0].set(title='Học hệ số rồi dự đoán x mới', xlabel='x: đầu vào', ylabel='y: kết quả')
    axes[0].legend(fontsize=9, loc='upper left')
    actual, predicted = np.array([3, 5, 7]), np.array([2, 5, 9])
    for index, (truth, prediction) in enumerate(zip(actual, predicted), start=1):
        axes[1].plot([index, index], [truth, prediction], color=red, linewidth=2, linestyle='--')
    axes[1].scatter([1, 2, 3], actual, s=65, color=blue, label='Giá trị thật', zorder=3)
    axes[1].scatter([1, 2, 3], predicted, s=75, color=orange, marker='x', label='Dự đoán minh họa khác', zorder=3)
    axes[1].set(title='Đo lỗi trên từng mẫu', xlabel='Mẫu đang chấm', ylabel='Số suất', xticks=[1, 2, 3])
    axes[1].legend(fontsize=9)
    figure.suptitle('Fit tìm quan hệ; metric đo dự đoán lệch bao nhiêu', fontweight='bold')
    figure.savefig(output / 'regression-and-errors.png', dpi=150)
    plt.close(figure)

    scores, labels = np.array([.9, .7, .4, .2]), np.array([1, 0, 1, 0])
    figure, axes = plt.subplots(1, 3, figsize=(12, 4.7), layout='constrained', sharey=True)
    for axis, threshold in zip(axes, [.5, .3, .1]):
        predictions = (scores >= threshold).astype(int)
        colors = [green if truth == prediction else red for truth, prediction in zip(labels, predictions)]
        axis.axvspan(threshold, 1.04, color=blue, alpha=.08)
        axis.axvline(threshold, color=blue, linestyle='--', label=f'Ngưỡng {threshold}')
        axis.scatter(scores, [4, 3, 2, 1], c=colors, s=85, zorder=3)
        for score, position, truth, prediction in zip(scores, [4, 3, 2, 1], labels, predictions):
            axis.annotate(f'thật {truth}, đoán {prediction}', (score, position), xytext=(0, 12), textcoords='offset points', ha='center', fontsize=9)
        true_positive = int(((labels == 1) & (predictions == 1)).sum())
        false_positive = int(((labels == 0) & (predictions == 1)).sum())
        false_negative = int(((labels == 1) & (predictions == 0)).sum())
        f1 = 2 * true_positive / (2 * true_positive + false_positive + false_negative)
        axis.set(title=f'Ngưỡng {threshold} → F1 = {f1:.2f}', xlabel='Score ước lượng lớp 1', xlim=(-.05, 1.06), ylim=(.5, 4.6), yticks=[1, 2, 3, 4], yticklabels=['D', 'C', 'B', 'A'])
        axis.legend(loc='lower right', fontsize=9)
    axes[0].set_ylabel('Bốn mẫu giữ nguyên score và nhãn thật')
    figure.suptitle('Đổi ngưỡng làm đổi quyết định — xanh: đúng, đỏ: sai', fontweight='bold')
    figure.savefig(output / 'threshold-decisions.png', dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout='constrained')
    centered = np.array([[-1, -1], [0, 0], [1, 1]])
    colors = [blue, orange, green]
    axes[0].plot([-1.5, 1.5], [-1.5, 1.5], color='#a5aebc', linewidth=2)
    axes[0].scatter(centered[:, 0], centered[:, 1], c=colors, s=90, zorder=3)
    axes[0].arrow(0, 0, .7, .7, width=.015, head_width=.11, color=red, length_includes_head=True)
    axes[0].text(-1.35, 1.18, 'Hướng đơn vị d = [1, 1] / √2', fontsize=10)
    axes[0].set(title='Hai cột sau khi trừ mean [2, 2]', xlabel='Cột 1 đã center', ylabel='Cột 2 đã center', xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect='equal')
    axes[0].axhline(0, color='#ccd3df', zorder=0)
    axes[0].axvline(0, color='#ccd3df', zorder=0)
    projected = centered @ (np.array([1, 1]) / np.sqrt(2))
    axes[1].axhline(0, color='#a5aebc', linewidth=2)
    axes[1].scatter(projected, [0, 0, 0], c=colors, s=90, zorder=3)
    for point, label in zip(projected, ['−√2', '0', '√2']):
        axes[1].annotate(label, (point, 0), xytext=(0, 15), textcoords='offset points', ha='center')
    axes[1].set(title='Một tọa độ dọc hướng d', xlabel='Tọa độ chiếu: dot(x đã center, d)', xlim=(-1.9, 1.9), ylim=(-.7, .7), yticks=[])
    figure.suptitle('PCA trong ví dụ ba điểm thẳng hàng', fontweight='bold')
    figure.savefig(output / 'pca-projection.png', dpi=150)
    plt.close(figure)
    print('Đã vẽ ba hình ví dụ tại:', output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
