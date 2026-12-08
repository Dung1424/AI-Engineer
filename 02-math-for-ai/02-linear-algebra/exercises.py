import math


def dot_product(a, b):
    """Hai list không rỗng, cùng chiều; nếu vi phạm thì báo ValueError."""
    raise NotImplementedError("TODO 1: nhân các cặp phần tử rồi cộng")


def vector_norm(values):
    """List số hữu hạn, không rỗng; trả độ dài L2, vector toàn 0 có norm=0."""
    raise NotImplementedError("TODO 2: căn bậc hai của tổng bình phương")


def cosine_similarity(a, b):
    """Dùng hai hàm trên; vector độ dài 0 hoặc sai chiều báo ValueError."""
    raise NotImplementedError("TODO 3: dot chia tích hai độ dài")


if __name__ == "__main__":
    print("Tính tay trước, rồi kiểm tra phần 02.")
