"""Policy cấu hình động: chất lượng, QR, dHash blocklist, Safety-Aware Vision Gating và phân 3 làn."""

from image_review.domain.schemas import Policy, Signal


def decide_vision_gating(
    policy,
    quality,
    safety,
    perceptual_matches=None,
    qr=None,
    force_vision=False,
):
    """Quyết định gọi Tầng 2 (Cloudflare Vision AI) hay bỏ qua an toàn theo Policy."""
    active_policy = policy if policy is not None else Policy()
    matches = perceptual_matches or []
    blocklist_hits = [item for item in matches if item.is_blocklist]
    qr_found = bool(qr and qr.found)

    if force_vision:
        return True, None, "Kiểm duyệt viên yêu cầu phân tích sâu thủ công bằng Vision AI."

    if active_policy.vision_mode == "off":
        return False, "policy_off", "Policy đang tắt Vision AI (vision_mode=off, chạy 100% local)."

    if blocklist_hits:
        return (
            False,
            "blocklist_fast_fail",
            "Dừng sớm ở Tầng 0: ảnh trùng Blocklist dHash đã từng bị từ chối — không tốn lượt gọi VLM.",
        )

    if active_policy.vision_mode == "always":
        return (
            True,
            None,
            "Policy đặt vision_mode=always: gọi Vision AI cho mọi ảnh không thuộc Blocklist.",
        )

    # Kiểm tra ảnh lỗi chất lượng quá nặng (trừ khi có mã QR cần soi ngữ cảnh lừa đảo).
    severe_small = min(quality.width, quality.height) < max(
        64, int(active_policy.min_short_side * 0.7)
    )
    severe_blur = quality.sharpness < max(5.0, active_policy.blur_threshold * 0.45)
    if (severe_small or severe_blur) and not qr_found:
        return (
            False,
            "severe_quality_fail",
            "Dừng sớm sau Tầng 1: ảnh quá nhỏ hoặc mờ nặng dưới ngưỡng — chuyển thẳng kiểm chất lượng, tiết kiệm VLM.",
        )

    # Tín hiệu rủi ro cục bộ buộc phải đẩy lên Tầng 2 Vision AI.
    local_triggers = []
    if qr_found:
        local_triggers.append("có mã QR")
    if matches:
        local_triggers.append("gần trùng dHash")
    if (
        safety.status == "ready"
        and safety.nsfw_score is not None
        and safety.nsfw_score >= active_policy.nsfw_review_threshold * 0.7
    ):
        local_triggers.append("điểm NSFW local đáng chú ý")

    if active_policy.vision_mode == "strict_cost_gated":
        if local_triggers:
            return (
                True,
                None,
                f"Gọi Vision AI (tiết kiệm quota) vì có tín hiệu cần kiểm sâu: {', '.join(local_triggers)}.",
            )
        return (
            False,
            "cost_gated_no_local_alert",
            "Bỏ qua VLM theo chế độ tiết kiệm quota: không có cờ QR, gần trùng hay lỗi nặng (chưa quét ngữ nghĩa AI).",
        )

    # Mặc định chuẩn thực tế: safety_gated (Safety-Aware Gating).
    if local_triggers:
        return (
            True,
            None,
            f"Gọi Vision AI (safety_gated) vì phát hiện tín hiệu: {', '.join(local_triggers)}.",
        )
    if safety.status == "ready" and safety.nsfw_score is not None:
        return (
            False,
            "safety_and_local_clear",
            "Bỏ qua VLM an toàn: model NSFW local sạch và không có cờ QR/trùng lặp.",
        )
    return (
        True,
        None,
        "Gọi Cloudflare Vision AI để nhận diện nội dung và đánh giá an toàn ngữ nghĩa.",
    )


def evaluate(
    quality,
    safety,
    policy=None,
    perceptual_matches=None,
    vision=None,
    qr=None,
):
    active_policy = policy if policy is not None else Policy()
    matches = perceptual_matches or []
    signals = []
    risk = 0

    def add(code, label, message, level="warning", weight=0):
        nonlocal risk
        signals.append(Signal(code=code, label=label, message=message, level=level))
        risk += weight

    if min(quality.width, quality.height) < active_policy.min_short_side:
        add(
            "small_image",
            "Ảnh nhỏ",
            f"Cạnh ngắn dưới {active_policy.min_short_side}px; có thể thiếu chi tiết.",
            weight=20,
        )
    if quality.brightness < active_policy.dark_brightness:
        add("dark_image", "Ảnh tối", "Độ sáng trung bình thấp; cần xem vùng chủ thể.", weight=20)
    elif quality.brightness > active_policy.bright_brightness:
        add(
            "bright_image",
            "Ảnh sáng mạnh",
            "Độ sáng trung bình cao; cần kiểm vùng cháy sáng.",
            weight=15,
        )
    if quality.sharpness < active_policy.blur_threshold:
        add(
            "low_detail",
            "Ít chi tiết / có thể mờ",
            "Độ biến thiên biên thấp, cũng có thể do nền phẳng; không kết luận chắc ảnh bị mờ.",
            weight=25,
        )

    if qr is not None and qr.found:
        preview = "; ".join(qr.payloads[:2])
        add(
            "qr_detected",
            "Phát hiện mã QR trong ảnh",
            f"Quét thấy mã QR ({preview}); cần kiểm tra rủi ro spam, quảng cáo hoặc lừa đảo.",
            level="attention",
            weight=45,
        )

    blocklist_hits = [item for item in matches if item.is_blocklist]
    if blocklist_hits:
        best = blocklist_hits[0]
        add(
            "blocklist_match",
            "Trùng ảnh đã từ chối (Blocklist)",
            (
                f"Gần trùng với ảnh đã bị từ chối '{best.matched_name}' "
                f"(khoảng cách dHash = {best.hamming_distance} bit)."
            ),
            level="attention",
            weight=85,
        )
    elif matches:
        best = matches[0]
        add(
            "near_duplicate",
            "Ảnh gần trùng trong kho",
            (
                f"Ảnh rất giống '{best.matched_name}' đã có trong kho "
                f"(khoảng cách dHash = {best.hamming_distance} bit)."
            ),
            level="warning",
            weight=25,
        )

    vision_ready = bool(vision is not None and vision.status == "ready")
    if safety.status != "ready" or safety.nsfw_score is None:
        if not vision_ready:
            add(
                "content_not_assessed",
                "Chưa đánh giá nội dung nhạy cảm",
                safety.message,
                level="attention",
                weight=10,
            )
    elif safety.nsfw_score >= active_policy.nsfw_review_threshold:
        add(
            "content_flag",
            "Cần kiểm tra nội dung",
            "Model NSFW vượt ngưỡng tham khảo; chuyển người duyệt, chưa tự kết luận vi phạm.",
            level="attention",
            weight=80,
        )
    else:
        add(
            "content_scope",
            "Phạm vi model có giới hạn",
            "Điểm NSFW thấp không kiểm chứng bạo lực, bản quyền hoặc các chính sách khác.",
            level="info",
            weight=0,
        )

    vision_high_risk = False
    if vision_ready:
        if vision.safety_risk == "high":
            vision_high_risk = True
            flags_label = ", ".join(vision.flags) if vision.flags else "rủi ro cao"
            add(
                "vision_flag",
                "Vision AI gắn cờ rủi ro cao",
                f"Vision AI phát hiện dấu hiệu cần kiểm kỹ ({flags_label}): {vision.reasoning_vi or ''}".strip(),
                level="attention",
                weight=75,
            )
        elif vision.safety_risk == "medium" or vision.flags:
            flags_label = ", ".join(vision.flags) if vision.flags else "rủi ro trung bình"
            add(
                "vision_warning",
                "Vision AI lưu ý kiểm tra",
                f"Vision AI gắn lưu ý ({flags_label}): {vision.reasoning_vi or ''}".strip(),
                level="warning",
                weight=30,
            )

    risk_score = min(100, max(0, int(risk)))
    codes = {signal.code for signal in signals}
    has_content_alert = bool(codes & {"content_flag", "blocklist_match", "vision_flag"})
    has_quality_alert = bool(
        codes & {"small_image", "dark_image", "bright_image", "low_detail", "near_duplicate"}
    )
    recommendation = (
        "check_content"
        if (has_content_alert or "qr_detected" in codes)
        else ("check_quality" if has_quality_alert else "review")
    )
    if has_content_alert or risk_score >= 70:
        priority = "critical"
    elif risk_score >= 35 or has_quality_alert or "qr_detected" in codes:
        priority = "high"
    else:
        priority = "normal"
    sensitive_blur = bool(
        ("content_flag" in codes) or ("blocklist_match" in codes) or vision_high_risk
    )
    return active_policy, signals, recommendation, risk_score, priority, sensitive_blur


def compute_routing_lane(signals, risk_score, safety, vision, policy=None):
    """Phân 3 làn kiểm duyệt: red (khẩn/chặn), yellow (người duyệt), green (an toàn rõ)."""
    active_policy = policy if policy is not None else Policy()
    codes = {signal.code for signal in signals}
    if bool(codes & {"content_flag", "blocklist_match", "vision_flag"}) or risk_score >= 70:
        return "red"

    blocking_yellow = {
        "small_image",
        "dark_image",
        "bright_image",
        "low_detail",
        "near_duplicate",
        "qr_detected",
        "vision_warning",
    }
    if codes & blocking_yellow:
        return "yellow"

    vision_clear = bool(
        vision is not None
        and vision.status == "ready"
        and vision.safety_risk == "low"
        and not vision.flags
    )
    local_safety_clear = bool(
        safety is not None
        and safety.status == "ready"
        and safety.nsfw_score is not None
        and safety.nsfw_score < active_policy.nsfw_review_threshold
    )
    if vision_clear or local_safety_clear:
        return "green"
    return "yellow"
