import math


def conditional_probability(joint_count, condition_count):
    """Hai số đếm nguyên: 0 <= joint_count <= condition_count, condition_count > 0."""
    raise NotImplementedError("TODO 1: chọn đúng nhóm làm mẫu số; sai miền báo ValueError")


def bayes_posterior(prior, likelihood, false_positive_rate):
    """Ba xác suất hữu hạn trong [0, 1]; mẫu số 0 hoặc sai miền báo ValueError."""
    raise NotImplementedError("TODO 2: tính P(spam | bị đánh dấu)")


def binomial_probability(successes, trials, probability):
    """Đếm thành công trong trials phép thử độc lập có cùng xác suất; kiểm tra miền."""
    raise NotImplementedError("TODO 3: dùng math.comb và công thức nhị thức")


if __name__ == "__main__":
    print("Tự lập bảng đếm trước khi dùng công thức.")
