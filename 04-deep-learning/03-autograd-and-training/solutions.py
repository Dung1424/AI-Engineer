"""Đáp án tham khảo về autograd và cập nhật SGD."""
import math
import torch

def scalar_gradients(feature, target, weight, bias):
    """Mọi số hữu hạn. L=(w*x+b-y)^2 một mẫu. Dùng autograd, trả dict weight/bias là float gradient."""
    if not all(math.isfinite(value) for value in [feature,target,weight,bias]):
        raise ValueError("Các số phải hữu hạn.")
    weight_tensor=torch.tensor(float(weight),dtype=torch.float64,requires_grad=True)
    bias_tensor=torch.tensor(float(bias),dtype=torch.float64,requires_grad=True)
    loss=(weight_tensor*feature+bias_tensor-target)**2
    loss.backward()
    return {'weight':weight_tensor.grad.item(),'bias':bias_tensor.grad.item()}

def sgd_update(value, gradient, learning_rate):
    """Ba số hữu hạn, learning_rate>0; trả một bước SGD cơ bản. Sai báo ValueError."""
    if not all(math.isfinite(item) for item in [value,gradient,learning_rate]) or learning_rate<=0:
        raise ValueError("Cần số hữu hạn và learning rate dương.")
    return value-learning_rate*gradient
