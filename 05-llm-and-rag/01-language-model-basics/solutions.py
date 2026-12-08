"""Đáp án tham khảo, thử tự làm trước khi mở."""

def encode_utf8(text):
    """Nhận str, trả list byte IDs 0..255; đây là byte tokenizer minh họa. Sai kiểu báo ValueError."""
    if not isinstance(text,str): raise ValueError("Cần chuỗi.")
    return list(text.encode('utf-8'))

def context_budget(context_limit, reserved_output, instruction_tokens):
    """Ba int không âm, context_limit>0. Trả phần còn lại,không được âm; sai báo ValueError."""
    if any(type(value) is not int or value<0 for value in [context_limit,reserved_output,instruction_tokens]) or context_limit==0:
        raise ValueError("Budget phải là số nguyên hợp lệ.")
    remaining=context_limit-reserved_output-instruction_tokens
    if remaining<0: raise ValueError("Phần đã dành vượt cửa sổ.")
    return remaining
