"""Đáp án metric bằng các phép tính đã học, không gọi metric sklearn."""
import math

def constant_mean(values):
    """List hữu hạn không rỗng; trả dự đoán hằng bằng mean train, sai báo ValueError."""
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError("Cần list số hữu hạn không rỗng.")
    return sum(values) / len(values)

def regression_metrics(actual, predicted):
    """Hai list số hữu hạn cùng độ dài >0; trả mae,mse,rmse; sai báo ValueError."""
    if not actual or len(actual) != len(predicted) or not all(math.isfinite(value) for value in [*actual, *predicted]):
        raise ValueError("Cần hai list hữu hạn cùng độ dài và không rỗng.")
    errors = [estimate - truth for truth, estimate in zip(actual, predicted)]
    mse = sum(error ** 2 for error in errors) / len(errors)
    return {"mae": sum(abs(error) for error in errors) / len(errors), "mse": mse, "rmse": math.sqrt(mse)}
