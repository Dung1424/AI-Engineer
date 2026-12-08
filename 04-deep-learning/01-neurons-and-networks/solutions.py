"""Đáp án tham khảo; tự làm trước khi đối chiếu."""
import math

def neuron_value(features, weights, bias):
    """Hai list cùng độ dài >0, mọi giá trị hữu hạn. Trả ReLU(dot+bias); sai báo ValueError."""
    if len(features)!=len(weights) or not features or not all(math.isfinite(value) for value in [*features,*weights,bias]):
        raise ValueError("Đặc trưng/trọng số phải khớp và hữu hạn.")
    return max(0.,sum(value*weight for value,weight in zip(features,weights))+bias)

def parameter_count(layer_sizes):
    """List >=2 kích thước nguyên dương. Mọi Linear có bias; không tính activation. Sai báo ValueError."""
    if len(layer_sizes)<2 or any(type(size) is not int or size<1 for size in layer_sizes):
        raise ValueError("Cần ít nhất hai kích thước lớp nguyên dương.")
    return sum(left*right+right for left,right in zip(layer_sizes,layer_sizes[1:]))
