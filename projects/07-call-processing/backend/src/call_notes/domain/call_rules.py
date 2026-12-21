"""Luật xác định dùng làm lưới an toàn: gán vai trò Nhân viên/Khách và điểm QA/cảm xúc dự phòng khi LLM thiếu trường."""

import re

GREETING_RE = re.compile(
    r"\b(xin chào|chào anh|chào chị|chào quý khách|em là|tổng đài|cảm ơn anh|cảm ơn chị|hello|thank you for calling)\b",
    re.I,
)
EMPATHY_RE = re.compile(
    r"\b(xin lỗi|rất tiếc|hiểu|thông cảm|bất tiện|rất lấy làm tiếc|sorry|apologize|understand)\b",
    re.I,
)
RESOLUTION_RE = re.compile(
    r"\b(kiểm tra|mã vận đơn|gửi lại|đổi trả|hoàn tiền|hỗ trợ|hướng xử lý|xác minh|check|tracking|refund|resolve|send)\b",
    re.I,
)
FOLLOWUP_RE = re.compile(
    r"\b(chiều mai|hôm nay|trong vòng|giờ|ngày|email|gọi lại|nhắn|trước|tomorrow|today|by |email|call back)\b",
    re.I,
)
CLOSING_RE = re.compile(
    r"\b(cảm ơn|còn cần hỗ trợ|chúc anh|chúc chị|chào tạm biệt|thank you|anything else|goodbye)\b",
    re.I,
)
FRUSTRATED_RE = re.compile(
    r"\b(bực|quá tệ|thất vọng|khiếu nại|lừa đảo|chờ quá lâu|hủy đơn|không chấp nhận|trễ quá|mệt mỏi|unacceptable|angry|terrible|cancel|frustrated)\b",
    re.I,
)
NEGATIVE_RE = re.compile(
    r"\b(chưa nhận|lỗi|sai|hỏng|trễ|chậm|thiếu|không thấy|vấn đề|sự cố|missing|late|delayed|broken|problem|issue)\b",
    re.I,
)
POSITIVE_RE = re.compile(
    r"\b(cảm ơn|tốt quá|hài lòng|nhanh|ổn rồi|đồng ý|ok cảm ơn|tuyệt vời|thank you|great|helpful|appreciate|resolved)\b",
    re.I,
)
DUE_EXTRACT_RE = re.compile(
    r"\b(trước \d+\s*giờ[^.,;]*|chiều mai|sáng mai|hôm nay|trong vòng \d+\s*(?:giờ|ngày)|by [A-Za-z0-9 ]{2,25}|tomorrow(?: afternoon| morning)?)\b",
    re.I,
)


def qa_grade(score: int) -> str:
    if score >= 85:
        return "Xuất sắc"
    if score >= 70:
        return "Đạt chuẩn"
    if score >= 50:
        return "Cần cải thiện"
    return "Cảnh báo QA"


def _cite(seg) -> dict:
    return {"segment_id": seg["id"], "quote": seg["text"][:450].strip()}


def _cues(patterns: list) -> list:
    return [re.compile(pattern, re.I) for pattern in patterns]


# Dấu hiệu lời của nhân viên tổng đài (tự xưng, xin lỗi, cam kết, xưng hô "anh/chị" với khách).
AGENT_CUES = _cues(
    [
        r"\b(chăm sóc khách hàng|bộ phận (?:chăm sóc|hỗ trợ|tư vấn|kỹ thuật)|tổng đài (?:nghe|hỗ trợ|viên))\b",
        r"\b(?:có thể |xin )?(?:hỗ trợ|giúp) (?:gì|được gì)\b",
        r"\bem (?:là|xin|sẽ|đã|cam kết|ghi nhận|kiểm tra|thấy|rất|thành thật|cảm ơn|chào|nghe)\b",
        r"\b(?:xin lỗi|xin phép) (?:anh|chị|quý khách|về)\b",
        r"\bbên (?:em|tôi|mình|chúng tôi)\b",
        r"\b(?:chúng tôi|chúng em)\b",
        r"^\s*dạ\b|\bdạ (?:vâng|em|anh|chị|không)\b",
        r"\b(?:anh|chị|quý khách) (?:vui lòng|cho em|đọc giúp|cung cấp|yên tâm|chờ|cứ|tự gọi)\b",
        r"\b(?:chúc|cảm ơn) (?:anh|chị|quý khách)\b",
        r"\btôi (?:sẽ|đã) (?:kiểm tra|gửi|chuyển|liên hệ|gọi lại|xử lý|ghi nhận)\b",
        r"\b(?:nói nhanh đi|tôi nói rồi|hệ thống đang|gọi lên đây|ừ tùy)\b",
        r"\b(?:mã vận đơn|lệnh giao|lịch hẹn|kỹ thuật viên|ghi nhận)\b.*\b(?:em|bên em|chúng tôi)\b",
    ]
)
# Dấu hiệu lời của khách (nêu vấn đề, xưng "tôi/chị/anh" về chính mình, gọi nhân viên là "em/bạn/cậu").
CUSTOMER_CUES = _cues(
    [
        r"\btôi (?:rất|quá|vừa|muốn|cần|đã (?:mua|đặt|thanh toán|nhận|gọi)|đặt|thanh toán|đang|sẽ (?:khiếu nại|đăng|hủy|đợi|làm căng)|yên tâm|đồng ý|lo)\b",
        r"\b(?:của tôi|giúp tôi|cho tôi|với tôi|gọi cho tôi)\b",
        r"\b(?:chào|cảm ơn) (?:em|bạn|cậu|cô|bác)\b",
        r"\b(?:bạn|cậu|các anh|các bạn) (?:kiểm tra|làm|xử lý|nói|giúp|phục vụ|vô trách nhiệm)\b",
        r"\b(?:bực|bức xúc|chán|tệ|lừa đảo|vô trách nhiệm|khiếu nại|đăng toàn bộ|hủy hợp đồng|hủy đơn)\b",
        r"\b(?:chị|anh) (?:muốn|cần|nhận|đặt|thấy|đang dùng|bên kế toán|vừa|hôm qua)\b",
        r"\b(?:số|email|mã phiếu|mã đơn|căn cước)[^.?!]{0,30}(?:của (?:tôi|chị|anh)|là)\b",
        r"\b(?:cảm ơn em|nhanh quá|tuyệt vời|yên tâm rồi|ok cảm ơn)\b",
        r"\b(?:tôi|chị|anh) (?:đợi|chờ) (?:đúng|đến)\b",
        r"\b(?:tôi rất|chị rất|anh rất) (?:lo|bực|bức xúc)\b",
    ]
)


def _cue_score(text: str) -> float:
    agent = sum(2.0 for rule in AGENT_CUES if rule.search(text))
    customer = sum(2.0 for rule in CUSTOMER_CUES if rule.search(text))
    return max(-5.0, min(5.0, agent - customer))


def infer_speakers(segments: list, hints: dict = None) -> dict:
    """Gán vai trò Nhân viên/Khách theo cả chuỗi hội thoại thay vì từng đoạn rời rạc.

    - Điểm từ khóa vai trò + gợi ý của LLM (nếu có) làm bằng chứng cho từng đoạn.
    - Khoảng ngắt giữa các đoạn: đoạn liền nhau nhiều khả năng cùng người nói (Whisper hay cắt
      một lượt nói thành nhiều đoạn); khoảng lặng dài nghiêng về đổi lượt.
    - Vai trò người dùng đã sửa tay luôn được giữ nguyên.
    - Giải bằng Viterbi 2 trạng thái để không tạo chuỗi đổi vai vô lý.
    """
    if not segments:
        return {}
    hints = hints or {}
    states = ("agent", "customer")
    emission = []
    for idx, seg in enumerate(segments):
        score = _cue_score(seg["text"])
        values = [score * 0.5, -score * 0.5]
        hint = hints.get(str(seg["id"]))
        if hint in states:
            values[states.index(hint)] += 1.0
        manual = seg.get("speaker")
        if manual in states:
            values[states.index(manual)] += 10.0
        if idx == 0:
            values[0] += 0.8  # nhân viên thường là người mở máy
        emission.append(values)

    def stay_bonus(prev, cur) -> tuple:
        gap = float(cur.get("start", 0.0)) - float(prev.get("end", 0.0))
        if gap < 0.15:
            return 1.5, 0.0  # (phạt đổi vai, phạt giữ vai)
        if gap < 0.5:
            return 0.0, 0.3
        return 0.0, 0.6

    best = [emission[0][:]]
    back = []
    for idx in range(1, len(segments)):
        switch_cost, stay_cost = stay_bonus(segments[idx - 1], segments[idx])
        row, pointers = [], []
        for cur in range(2):
            options = []
            for prev in range(2):
                penalty = switch_cost if prev != cur else stay_cost
                options.append(best[-1][prev] - penalty)
            prev_best = 0 if options[0] >= options[1] else 1
            row.append(options[prev_best] + emission[idx][cur])
            pointers.append(prev_best)
        best.append(row)
        back.append(pointers)
    state = 0 if best[-1][0] >= best[-1][1] else 1
    path = [state]
    for pointers in reversed(back):
        state = pointers[state]
        path.append(state)
    path.reverse()
    return {str(seg["id"]): states[path[idx]] for idx, seg in enumerate(segments)}


def _segment_polarity(text: str) -> tuple:
    if FRUSTRATED_RE.search(text):
        return "frustrated", 18, "Khách tỏ rõ bức xúc hoặc nhắc khiếu nại/hủy đơn."
    if NEGATIVE_RE.search(text) and not POSITIVE_RE.search(text):
        return "negative", 36, "Khách phản ánh sự cố/chậm trễ cần xử lý."
    if POSITIVE_RE.search(text) and not NEGATIVE_RE.search(text):
        return "positive", 82, "Khách phản hồi tích cực hoặc xác nhận hài lòng."
    return "neutral", 58, "Trao đổi thông tin trung tính."


def build_heuristic_qa_and_sentiment(segments: list, speaker_labels: dict) -> tuple:
    if not segments:
        return None, None

    def find_match(pattern):
        for seg in segments:
            if pattern.search(seg["text"]):
                return seg
        return None

    c_greet = find_match(GREETING_RE)
    c_emp = find_match(EMPATHY_RE)
    c_res = find_match(RESOLUTION_RE)
    c_fol = find_match(FOLLOWUP_RE)
    c_close = find_match(CLOSING_RE)

    has_negative_customer = any(
        FRUSTRATED_RE.search(s["text"]) or NEGATIVE_RE.search(s["text"]) for s in segments
    )

    criteria = [
        {
            "key": "greeting_politeness",
            "label": "Chào hỏi & Thái độ",
            "score": 18 if c_greet else 13,
            "max_score": 20,
            "reason": "Có lời chào/xưng hô lịch sự với khách hàng."
            if c_greet
            else "Chưa ghi nhận rõ câu chào chuẩn ở phần mở đầu.",
            "citations": [_cite(c_greet)] if c_greet else [],
        },
        {
            "key": "empathy_listening",
            "label": "Lắng nghe & Thấu hiểu",
            "score": 18 if c_emp else (11 if has_negative_customer else 15),
            "max_score": 20,
            "reason": "Nhân viên có lời xin lỗi/đồng cảm với bất tiện của khách."
            if c_emp
            else (
                "Khách có phản ánh sự cố nhưng thiếu câu xin lỗi/đồng cảm rõ ràng."
                if has_negative_customer
                else "Nắm bắt được yêu cầu cơ bản trong cuộc gọi."
            ),
            "citations": [_cite(c_emp)] if c_emp else [],
        },
        {
            "key": "resolution_clarity",
            "label": "Giải pháp & Độ rõ ràng",
            "score": 22 if c_res else 12,
            "max_score": 25,
            "reason": "Nêu rõ bước kiểm tra/xử lý cụ thể cho khách hàng."
            if c_res
            else "Chưa thấy phương án giải quyết cụ thể trong bản chép.",
            "citations": [_cite(c_res)] if c_res else [],
        },
        {
            "key": "commitment_followup",
            "label": "Cam kết & Bước tiếp theo",
            "score": 18 if c_fol else 10,
            "max_score": 20,
            "reason": "Có mốc thời gian hoặc kênh liên hệ lại rõ ràng."
            if c_fol
            else "Thiếu mốc thời gian cam kết phản hồi tiếp theo.",
            "citations": [_cite(c_fol)] if c_fol else [],
        },
        {
            "key": "closing_professionalism",
            "label": "Kết thúc cuộc gọi",
            "score": 13 if c_close else 9,
            "max_score": 15,
            "reason": "Có câu cảm ơn/xác nhận kết thúc lịch sự."
            if c_close
            else "Chưa có câu chào kết xác nhận hài lòng cuối cuộc gọi.",
            "citations": [_cite(c_close)] if c_close else [],
        },
    ]
    total_score = sum(c["score"] for c in criteria)
    strengths = [c["reason"] for c in criteria if c["score"] >= int(c["max_score"] * 0.8)][:3]
    coaching = [
        f"{c['label']}: {c['reason']}" for c in criteria if c["score"] < int(c["max_score"] * 0.75)
    ][:3]
    if not coaching:
        coaching = ["Duy trì phong cách rõ ràng, luôn chốt lại mốc thời gian cụ thể với khách."]

    scorecard = {
        "total_score": total_score,
        "grade": qa_grade(total_score),
        "criteria": criteria,
        "strengths": strengths or ["Hoàn thành trao đổi thông tin cơ bản."],
        "coaching_tips": coaching,
    }

    # Cảm xúc khách hàng theo 3 chặng (Đầu -> Giữa -> Cuối).
    n = len(segments)
    thirds = [
        segments[: max(1, n // 3)],
        segments[max(1, n // 3) : max(2, (2 * n) // 3)] or [segments[n // 2]],
        segments[max(1, (2 * n) // 3) :] or [segments[-1]],
    ]
    stage_labels = []
    for bucket in thirds:
        bucket_scores = [_segment_polarity(s["text"])[1] for s in bucket]
        avg_b = sum(bucket_scores) / max(1, len(bucket_scores))
        if avg_b < 28:
            stage_labels.append("frustrated")
        elif avg_b < 48:
            stage_labels.append("negative")
        elif avg_b >= 70:
            stage_labels.append("positive")
        else:
            stage_labels.append("neutral")

    signals = []
    all_scores = []
    for seg in segments:
        pol, sc, note = _segment_polarity(seg["text"])
        all_scores.append(sc)
        if pol in {"frustrated", "negative", "positive"}:
            signals.append(
                {
                    "segment_id": seg["id"],
                    "quote": seg["text"][:450].strip(),
                    "polarity": pol,
                    "note": note,
                }
            )
    # Ưu tiên trọng số đoạn cuối cuộc gọi nhiều hơn một chút (Peak-End rule trong CSKH).
    overall_score = round(0.6 * (sum(all_scores) / len(all_scores)) + 0.4 * all_scores[-1])
    overall_score = max(0, min(100, int(overall_score)))
    if stage_labels[2] == "frustrated" or overall_score < 28:
        overall_label = "frustrated"
    elif overall_score < 48:
        overall_label = "negative"
    elif overall_score >= 70:
        overall_label = "positive"
    else:
        overall_label = "neutral"

    if overall_label == "frustrated" or stage_labels[2] in {"frustrated", "negative"}:
        risk = "high"
    elif "frustrated" in stage_labels or overall_label == "negative":
        risk = "medium"
    else:
        risk = "low"

    if stage_labels[0] in {"frustrated", "negative"} and stage_labels[2] in {"neutral", "positive"}:
        sent_summary = "Khách ban đầu không hài lòng nhưng đã hạ nhiệt vào cuối cuộc gọi."
    elif risk == "high":
        sent_summary = "Khách còn bức xúc/chưa hài lòng ở cuối cuộc gọi — QA nên ưu tiên nghe lại."
    elif overall_label == "positive":
        sent_summary = "Cuộc gọi diễn ra tích cực, khách hàng hợp tác và hài lòng."
    else:
        sent_summary = "Cảm xúc khách hàng ở mức trung tính, trao đổi tập trung vào thông tin."

    sentiment = {
        "label": overall_label,
        "score": overall_score,
        "escalation_risk": risk,
        "trajectory": {
            "opening": stage_labels[0],
            "middle": stage_labels[1],
            "closing": stage_labels[2],
        },
        "summary": sent_summary,
        "signals": signals[:4],
    }
    return scorecard, sentiment
