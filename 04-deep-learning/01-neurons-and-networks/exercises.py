"""Bài tự làm; đọc docstring và thử tính tay trước khi viết code."""
import math

def neuron_value(features, weights, bias):
    """Hai list cùng độ dài >0, mọi giá trị hữu hạn. Trả ReLU(dot+bias); sai báo ValueError."""
    raise NotImplementedError('Tự viết neuron_value theo docstring và ví dụ bài học.')

def parameter_count(layer_sizes):
    """List >=2 kích thước nguyên dương. Mọi Linear có bias; không tính activation. Sai báo ValueError."""
    raise NotImplementedError('Tự viết parameter_count theo docstring và ví dụ bài học.')
