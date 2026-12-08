"""Đáp án tham khảo về shape conv và max pool."""
import torch

def conv_output_size(input_size, kernel_size, stride=1, padding=0, dilation=1):
    """Các đối số int; input/kernel/stride/dilation>0,padding>=0. Output phải >0; sai báo ValueError."""
    values=[input_size,kernel_size,stride,padding,dilation]
    if any(type(value) is not int for value in values) or min(input_size,kernel_size,stride,dilation)<=0 or padding<0:
        raise ValueError("Tham số kích thước không hợp lệ.")
    output=(input_size+2*padding-dilation*(kernel_size-1)-1)//stride+1
    if output<=0:
        raise ValueError("Kernel không tạo được output dương.")
    return output

def max_pool_2d(values, kernel_size=2):
    """Bảng 2D hữu hạn, kernel int dương không lớn hơn cạnh; stride=kernel,không padding,bỏ phần dư. Trả Tensor."""
    try:
        tensor=torch.as_tensor(values,dtype=torch.float32)
    except (TypeError,ValueError,RuntimeError) as exc:
        raise ValueError("Cần bảng số.") from exc
    if tensor.ndim!=2 or type(kernel_size) is not int or kernel_size<1 or min(tensor.shape)<kernel_size or not torch.isfinite(tensor).all():
        raise ValueError("Bảng hoặc kernel không hợp lệ.")
    return torch.nn.functional.max_pool2d(tensor[None,None],kernel_size)[0,0]
