"""Đáp án tham khảo biến logits và kiểm tra response."""
import math
import torch

def probabilities_from_logits(logits):
    """Bảng logits 2D [N,C],N>=1,C>=2,hữu hạn; trả list các list softmax theo trục lớp. Sai ValueError."""
    try:
        tensor=torch.as_tensor(logits,dtype=torch.float64)
    except (TypeError,ValueError,RuntimeError) as exc:
        raise ValueError("Cần bảng logits số.") from exc
    if tensor.ndim!=2 or tensor.shape[0]<1 or tensor.shape[1]<2 or not torch.isfinite(tensor).all():
        raise ValueError("Logits phải [N,C] hữu hạn,C>=2.")
    return tensor.softmax(dim=1).tolist()

def validate_response(payload):
    """Dict đúng label,predicted_probability,probabilities,model_version; 10 score hữu hạn [0,1] tổng gần 1(tol1e-5),label argmax theo 0..9,score khớp 1e-6,version str không rỗng. Trả bản sao; sai ValueError."""
    if set(payload)!={'label','predicted_probability','probabilities','model_version'}:
        raise ValueError("Sai khóa response.")
    classes=[str(index) for index in range(10)]
    scores=payload['probabilities']
    if not isinstance(scores,dict) or set(scores)!=set(classes):
        raise ValueError("Cần đủ mười lớp.")
    values=list(scores.values())+[payload['predicted_probability']]
    if any(type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=1 for value in values):
        raise ValueError("Score phải hữu hạn trong [0,1].")
    best=max(classes,key=scores.__getitem__)
    if abs(sum(scores.values())-1)>1e-5 or payload['label']!=best or not math.isclose(payload['predicted_probability'],scores[best],abs_tol=1e-6,rel_tol=0) or not isinstance(payload['model_version'],str) or not payload['model_version'].strip():
        raise ValueError("Score,nhãn hoặc phiên bản không khớp.")
    return dict(payload)
