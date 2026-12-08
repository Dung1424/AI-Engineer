"""Đối chiếu phép tính nền bằng Python chuẩn, không cần thư viện ngoài."""

import math


def main():
    previous, current = 80, 100
    ratio = (current - previous) / previous
    print("Từ 80 lên 100: tăng", current - previous, "; tỷ lệ tăng:", f"{ratio:.0%}")
    coefficient, offset, target = 4, 10, 30
    x = (target - offset) / coefficient
    print("Giải 4*x+10=30: x=", x, "; thế ngược:", coefficient * x + offset)
    print("Quy tắc 2*x+1 với x=0,1,2:", [2 * value + 1 for value in [0, 1, 2]])
    print("Căn bậc hai của 25:", math.sqrt(25), "; log cơ số 2 của 8:", math.log2(8))
    values = [2, 4, 6]
    print("Tổng:", sum(values), "; tổng bình phương:", sum(value ** 2 for value in values))
    print("Bình phương tổng:", sum(values) ** 2)
    print("Đây là đối chiếu phép tính; chưa có quá trình huấn luyện model.")


if __name__ == "__main__":
    main()
