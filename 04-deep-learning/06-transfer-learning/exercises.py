"""Bài tự làm; đọc docstring và thử tính tay trước khi viết code."""
from torch import nn

def configure_head_only(model, num_classes):
    """Model có fc=nn.Linear; num_classes int>=2. Freeze phần cũ, thay head, backbone eval/head train. Trả model; sai ValueError."""
    raise NotImplementedError('Tự viết configure_head_only theo docstring và ví dụ bài học.')
