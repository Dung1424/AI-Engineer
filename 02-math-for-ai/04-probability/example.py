import math


def main():
    true_positive, false_positive, false_negative, true_negative = 40, 10, 20, 30
    total = true_positive + false_positive + false_negative + true_negative
    prior = (true_positive + false_negative) / total
    likelihood = true_positive / (true_positive + false_negative)
    false_positive_rate = false_positive / (false_positive + true_negative)
    posterior = prior * likelihood / (prior * likelihood + (1 - prior) * false_positive_rate)
    print("Xác suất spam trước khi nhìn nhãn:", prior)
    print("P(bị đánh dấu | spam):", round(likelihood, 6))
    print("P(spam | bị đánh dấu):", round(posterior, 6))
    print("Cách đếm trực tiếp:", true_positive / (true_positive + false_positive))
    print("Đúng 2 lần ngửa khi tung 3 lần đồng xu cân bằng:", math.comb(3, 2) * 0.5 ** 3)


if __name__ == "__main__":
    main()
