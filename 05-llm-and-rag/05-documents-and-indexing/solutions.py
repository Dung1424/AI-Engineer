"""Đáp án tham khảo offset theo ký tự,không phải token."""

def chunk_ranges(total_length,chunk_size,overlap):
    """Các int,total_length>=0,chunk_size>0,0<=overlap<chunk_size. Trả list tuple[start,end),không chunk rỗng. Sai ValueError."""
    if any(type(value) is not int for value in [total_length,chunk_size,overlap]) or total_length<0 or chunk_size<=0 or not 0<=overlap<chunk_size:
        raise ValueError("Cấu hình chunk không hợp lệ.")
    result=[]
    start=0
    while start<total_length:
        end=min(start+chunk_size,total_length)
        result.append((start,end))
        if end==total_length: break
        start=end-overlap
    return result
