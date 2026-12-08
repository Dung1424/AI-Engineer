"""Đáp án tham khảo kiểm tra manifest chia tập."""

def check_disjoint_splits(splits, total_count):
    """Dict đúng train/validation/test, mỗi list ID int không rỗng/trùng; phủ đúng range(total_count),rời nhau. Trả True; sai ValueError."""
    if type(total_count) is not int or total_count<3 or set(splits)!={'train','validation','test'}:
        raise ValueError("Cần đúng ba tập và tổng mẫu hợp lệ.")
    groups=[]
    for values in splits.values():
        if not values or any(type(value) is not int for value in values) or len(values)!=len(set(values)):
            raise ValueError("ID phải nguyên, không rỗng hoặc lặp trong tập.")
        groups.append(set(values))
    if any(groups[left]&groups[right] for left in range(3) for right in range(left+1,3)) or set.union(*groups)!=set(range(total_count)):
        raise ValueError("Tập trùng hoặc không phủ đúng các ID.")
    return True
