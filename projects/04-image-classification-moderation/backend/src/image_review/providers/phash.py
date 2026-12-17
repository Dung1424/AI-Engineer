"""Perceptual Hash (dHash 64-bit) và khoảng cách Hamming để phát hiện ảnh gần trùng & blocklist."""

import numpy as np
from PIL import Image


def compute_dhash(image: Image.Image) -> str:
    """Tính chuỗi hex 16 ký tự (64-bit difference hash) bền vững với resize và nén lại JPEG."""
    gray = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    value = 0
    for bit in diff.flatten():
        value = (value << 1) | int(bool(bit))
    return f"{value:016x}"


def hamming_distance(hash_a: str, hash_b: str) -> int:
    """Đếm số bit khác nhau giữa hai dHash 64-bit (0 = giống hệt về cảm nhận thị giác)."""
    if not hash_a or not hash_b or len(hash_a) != 16 or len(hash_b) != 16:
        return 64
    try:
        xor = int(hash_a, 16) ^ int(hash_b, 16)
    except ValueError:
        return 64
    return bin(xor).count("1")
