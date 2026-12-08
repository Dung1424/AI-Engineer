import math


def conditional_probability(joint_count, condition_count):
    if type(joint_count) is not int or type(condition_count) is not int:
        raise ValueError("Số đếm phải là số nguyên.")
    if condition_count <= 0 or not 0 <= joint_count <= condition_count:
        raise ValueError("Nhóm điều kiện phải khác rỗng và chứa phần giao.")
    return joint_count / condition_count


def bayes_posterior(prior, likelihood, false_positive_rate):
    if any(not math.isfinite(value) or not 0 <= value <= 1
           for value in (prior, likelihood, false_positive_rate)):
        raise ValueError("Xác suất phải hữu hạn và thuộc [0, 1].")
    numerator = prior * likelihood
    denominator = numerator + (1 - prior) * false_positive_rate
    if denominator == 0:
        raise ValueError("Không thể điều kiện hóa trên sự kiện có xác suất 0.")
    return numerator / denominator


def binomial_probability(successes, trials, probability):
    if type(successes) is not int or type(trials) is not int or not 0 <= successes <= trials:
        raise ValueError("Cần số lần thử nguyên không âm và 0 <= số thành công <= số lần thử.")
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("Xác suất phải hữu hạn và thuộc [0, 1].")
    return math.comb(trials, successes) * probability ** successes * (1 - probability) ** (trials - successes)
