import math


def dot_product(a, b):
    if not a or len(a) != len(b):
        raise ValueError("Hai vector phải cùng chiều và không rỗng.")
    return sum(left * right for left, right in zip(a, b))


def vector_norm(values):
    if not values:
        raise ValueError("Vector không được rỗng.")
    return math.sqrt(sum(value ** 2 for value in values))


def cosine_similarity(a, b):
    dot = dot_product(a, b)
    denominator = vector_norm(a) * vector_norm(b)
    if denominator == 0:
        raise ValueError("Cosine không xác định khi có vector độ dài 0.")
    return max(-1., min(1., dot / denominator))
