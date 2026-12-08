"""Từ nhãn thật và cảnh báo tới xác suất trong nhóm được cảnh báo."""


def run_case():
    true_positive, false_positive = 40, 10
    false_negative, true_negative = 20, 30
    total = true_positive + false_positive + false_negative + true_negative
    spam_count = true_positive + false_negative
    normal_count = false_positive + true_negative
    flagged_count = true_positive + false_positive
    prior = spam_count / total
    detection_rate = true_positive / spam_count
    false_positive_rate = false_positive / normal_count
    flagged_probability = detection_rate * prior + false_positive_rate * (1 - prior)
    posterior = detection_rate * prior / flagged_probability
    required_precision = .9
    action = "Chuyển kiểm tra thủ công" if posterior < required_precision else "Đạt ngưỡng minh họa"
    print("Bước 1 — Sau khi có nhãn thật: 40 cảnh báo đúng, 10 cảnh báo nhầm,")
    print("20 spam bị bỏ sót, 30 thư thường không cảnh báo.")
    print(f"Bước 2 — Tỷ lệ spam: {spam_count}/{total}={prior:.6f}")
    print(f"Tỷ lệ phát hiện trong spam: {true_positive}/{spam_count}={detection_rate:.6f}")
    print(f"Tỷ lệ báo nhầm trong thư thường: {false_positive}/{normal_count}={false_positive_rate:.6f}")
    print(f"Bước 3 — Xác suất có spam trong nhóm cảnh báo: {true_positive}/{flagged_count}={posterior:.6f}")
    print("Đối chiếu bằng Bayes cũng được:", posterior)
    print(f"Bước 4 — Quy tắc giả định yêu cầu tỷ lệ cảnh báo đúng ít nhất {required_precision:.0%}.")
    print("Kết quả theo quy tắc này:", action)
    print("Đây là tỷ lệ của nhóm; chưa phải xác suất riêng được hiệu chuẩn cho từng email.")
    return {"total": total, "prior": prior, "detection_rate": detection_rate,
            "false_positive_rate": false_positive_rate, "posterior": posterior,
            "flagged_probability": flagged_probability, "action": action}


if __name__ == "__main__":
    run_case()
