"""Kiểm tra môi trường; không tự cài gói hay thay đổi cấu hình."""

import importlib
import platform
import sys


def main():
    print("Python:", platform.python_version())
    print("Đường dẫn:", sys.executable)
    print("Môi trường riêng:", "Có" if sys.prefix != sys.base_prefix else "Chưa")
    for name in ("numpy", "matplotlib"):
        try:
            package = importlib.import_module(name)
        except ImportError:
            print(name + ": chưa cài; xem README phần chuẩn bị.")
        else:
            print(name + ": " + package.__version__)


if __name__ == "__main__":
    main()
