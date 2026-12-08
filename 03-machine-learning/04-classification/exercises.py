"""Bài tự làm; viết các hàm sau khi đã tính ví dụ nhỏ. Đáp án nằm riêng trong solutions.py."""
import math

def confusion_counts(actual, predicted):
    """Hai list nhãn 0/1 cùng độ dài >0; trả tp,fp,fn,tn, sai báo ValueError."""
    raise NotImplementedError('Tự viết confusion_counts sau khi tính ví dụ nhỏ.')

def binary_metrics(counts):
    """Dict đúng bốn số đếm nguyên không âm; mẫu số 0 cho metric 0 theo quy ước."""
    raise NotImplementedError('Tự viết binary_metrics sau khi tính ví dụ nhỏ.')

def apply_threshold(probabilities, threshold):
    """List score không rỗng và threshold hữu hạn trong [0,1]; quy tắc p>=t, sai báo ValueError."""
    raise NotImplementedError('Tự viết apply_threshold sau khi tính ví dụ nhỏ.')
