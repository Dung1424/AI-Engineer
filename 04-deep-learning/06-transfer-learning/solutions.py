"""Đáp án tham khảo cấu hình head-only cho model có fc là Linear."""
from torch import nn

def configure_head_only(model, num_classes):
    """Model có fc=nn.Linear; num_classes int>=2. Freeze phần cũ, thay head, backbone eval/head train. Trả model; sai ValueError."""
    if not isinstance(getattr(model,'fc',None),nn.Linear) or type(num_classes) is not int or num_classes<2:
        raise ValueError("Cần model có fc Linear và số lớp >=2.")
    input_size=model.fc.in_features
    for parameter in model.parameters():
        parameter.requires_grad=False
    model.fc=nn.Linear(input_size,num_classes)
    model.eval()
    model.fc.train()
    return model
