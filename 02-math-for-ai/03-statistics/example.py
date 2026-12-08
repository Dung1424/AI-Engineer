import numpy as np


def main():
    values = np.array([2., 4., 6.])
    print("Dữ liệu:", values.tolist())
    print("Trung bình:", float(values.mean()))
    print("Trung vị:", float(np.median(values)))
    print("Độ lệch khỏi trung bình:", (values - values.mean()).tolist())
    print("Phương sai chia n:", round(float(values.var(ddof=0)), 6))
    print("Phương sai chia n-1:", float(values.var(ddof=1)))
    print("Độ lệch chuẩn chia n:", round(float(values.std(ddof=0)), 6))
    print("Tương quan tuyến tính:", float(np.corrcoef([1., 2., 3.], [2., 4., 6.])[0, 1]))
    outlier = np.array([2., 4., 6., 100.])
    print("Khi có 100: mean =", float(outlier.mean()), "; median =", float(np.median(outlier)))


if __name__ == "__main__":
    main()
