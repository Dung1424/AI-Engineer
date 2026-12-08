"""Đáp án tham khảo về tensor."""
import torch

def as_feature_tensor(values):
    """Tạo tensor CPU float32 dạng bảng 2D không rỗng, mọi số hữu hạn; sai báo ValueError."""
    try:
        tensor=torch.as_tensor(values,dtype=torch.float32,device='cpu')
    except (TypeError,ValueError,RuntimeError) as exc:
        raise ValueError("Không tạo được bảng số.") from exc
    if tensor.ndim!=2 or 0 in tensor.shape or not torch.isfinite(tensor).all():
        raise ValueError("Cần bảng 2D hữu hạn không rỗng.")
    return tensor

def flatten_batch(features):
    """Tensor có >=2 trục, mọi trục không rỗng. Giữ trục đầu batch; sai báo ValueError."""
    if not isinstance(features,torch.Tensor) or features.ndim<2 or 0 in features.shape:
        raise ValueError("Cần tensor có batch và ít nhất một trục đặc trưng.")
    return features.flatten(start_dim=1)
