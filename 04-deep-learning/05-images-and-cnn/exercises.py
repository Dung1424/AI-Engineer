"""Bài tự làm; đọc docstring và thử tính tay trước khi viết code."""
import torch

def conv_output_size(input_size, kernel_size, stride=1, padding=0, dilation=1):
    """Các đối số int; input/kernel/stride/dilation>0,padding>=0. Output phải >0; sai báo ValueError."""
    raise NotImplementedError('Tự viết conv_output_size theo docstring và ví dụ bài học.')

def max_pool_2d(values, kernel_size=2):
    """Bảng 2D hữu hạn, kernel int dương không lớn hơn cạnh; stride=kernel,không padding,bỏ phần dư. Trả Tensor."""
    raise NotImplementedError('Tự viết max_pool_2d theo docstring và ví dụ bài học.')
