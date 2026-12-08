"""Bài tự làm; đọc docstring và thử tính tay trước khi viết code."""
import math
import torch

def scalar_gradients(feature, target, weight, bias):
    """Mọi số hữu hạn. L=(w*x+b-y)^2 một mẫu. Dùng autograd, trả dict weight/bias là float gradient."""
    raise NotImplementedError('Tự viết scalar_gradients theo docstring và ví dụ bài học.')

def sgd_update(value, gradient, learning_rate):
    """Ba số hữu hạn, learning_rate>0; trả một bước SGD cơ bản. Sai báo ValueError."""
    raise NotImplementedError('Tự viết sgd_update theo docstring và ví dụ bài học.')
