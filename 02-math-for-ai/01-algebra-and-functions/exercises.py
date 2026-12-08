"""Tự viết các phép tính đại số nền; chưa dùng loss hoặc gradient."""


def percent_change(previous, current):
    """Hai số hữu hạn, previous > 0; trả tỷ lệ dạng thập phân, vi phạm báo ValueError."""
    raise NotImplementedError("Tính mức thay đổi chia giá trị cũ.")


def solve_affine(coefficient, offset, target):
    """Giải coefficient*x+offset=target; số hữu hạn và coefficient khác 0, sai báo ValueError."""
    raise NotImplementedError("Đưa phần cộng về một phía rồi chia hệ số.")


def linear_predict(x, weight, bias):
    """Ba số hữu hạn; trả weight*x+bias, đầu vào không hữu hạn báo ValueError."""
    raise NotImplementedError("Thay đầu vào vào quy tắc đường thẳng.")


def sum_of_squares(values):
    """List số hữu hạn không rỗng; bình phương từng số rồi cộng, sai báo ValueError."""
    raise NotImplementedError("Phân biệt tổng bình phương với bình phương tổng.")
