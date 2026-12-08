"""Bài tự làm; đọc docstring và thử tính tay trước khi viết code."""
import math
import torch

def probabilities_from_logits(logits):
    """Bảng logits 2D [N,C],N>=1,C>=2,hữu hạn; trả list các list softmax theo trục lớp. Sai ValueError."""
    raise NotImplementedError('Tự viết probabilities_from_logits theo docstring và ví dụ bài học.')

def validate_response(payload):
    """Dict đúng label,predicted_probability,probabilities,model_version; 10 score hữu hạn [0,1] tổng gần 1(tol1e-5),label argmax theo 0..9,score khớp 1e-6,version str không rỗng. Trả bản sao; sai ValueError."""
    raise NotImplementedError('Tự viết validate_response theo docstring và ví dụ bài học.')
