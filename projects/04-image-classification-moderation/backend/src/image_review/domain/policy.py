"""Policy theo tín hiệu, độc lập với provider và quyết định cuối của người duyệt."""

from image_review.domain.schemas import Policy, Signal


def evaluate(quality, classification, safety):
    policy = Policy()
    signals = []

    def add(code, label, message, level="warning"):
        signals.append(Signal(code=code, label=label, message=message, level=level))

    if min(quality.width, quality.height) < policy.min_short_side:
        add(
            "small_image",
            "Ảnh nhỏ",
            f"Cạnh ngắn dưới {policy.min_short_side}px; có thể thiếu chi tiết.",
        )
    if quality.brightness < policy.dark_brightness:
        add("dark_image", "Ảnh tối", "Độ sáng trung bình thấp; cần xem vùng chủ thể.")
    elif quality.brightness > policy.bright_brightness:
        add("bright_image", "Ảnh sáng mạnh", "Độ sáng trung bình cao; cần kiểm vùng cháy sáng.")
    if quality.sharpness < policy.blur_threshold:
        add(
            "low_detail",
            "Ít chi tiết / có thể mờ",
            "Độ biến thiên biên thấp, cũng có thể do nền phẳng; không kết luận chắc ảnh bị mờ.",
        )
    if classification.status != "ready":
        add("classifier_unavailable", "Chưa phân loại được", classification.message)
    elif (
        not classification.predictions
        or classification.predictions[0].score < policy.uncertain_top1
    ):
        add(
            "uncertain_class",
            "Nhãn chưa rõ",
            "Điểm lớp đứng đầu thấp; ImageNet cũng có thể không chứa đúng loại ảnh này.",
        )
    if safety.status != "ready" or safety.nsfw_score is None:
        add("content_not_assessed", "Chưa đánh giá nội dung nhạy cảm", safety.message, "attention")
    elif safety.nsfw_score >= policy.nsfw_review_threshold:
        add(
            "content_flag",
            "Cần kiểm tra nội dung",
            "Model NSFW vượt ngưỡng tham khảo; chuyển người duyệt, chưa tự kết luận vi phạm.",
            "attention",
        )
    else:
        add(
            "content_scope",
            "Phạm vi model có giới hạn",
            "Điểm NSFW thấp không kiểm chứng bạo lực, bản quyền hoặc các chính sách khác.",
            "info",
        )
    recommendation = (
        "check_content"
        if any(signal.code == "content_flag" for signal in signals)
        else (
            "check_quality"
            if any(
                signal.code in {"small_image", "dark_image", "bright_image", "low_detail"}
                for signal in signals
            )
            else "review"
        )
    )
    return policy, signals, recommendation
