import numpy as np


def main():
    a = np.array([3., 4.])
    b = np.array([1., 2.])
    dot = float(a @ b)
    norm_a = float(np.linalg.norm(a))
    norm_b = float(np.linalg.norm(b))
    cosine = dot / (norm_a * norm_b)
    print("Cộng vector:", (a + b).tolist())
    print("Nhân vector với 2:", (2 * a).tolist())
    print("Dot product:", dot)
    print("Độ dài a:", norm_a)
    print("Độ dài b:", round(norm_b, 6))
    print("Cosine:", round(cosine, 6))
    print("Dot với vector vuông góc [4, -3]:", float(a @ np.array([4., -3.])))


if __name__ == "__main__":
    main()
