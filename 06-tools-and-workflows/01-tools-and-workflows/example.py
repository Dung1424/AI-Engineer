"""Hàm tính thuần và mô tả tool,không dùng model."""

from decimal import Decimal


def main():
    print("Float:", 0.1 + 0.2)
    print("Decimal từ chuỗi:", Decimal("0.1") + Decimal("0.2"))
    print("Dòng A001:", 2 * Decimal("10.10"), "USD")
    print("Hàm làm phép tính;tool còn cần schema,điều kiện và lỗi.")


if __name__ == "__main__":
    main()
