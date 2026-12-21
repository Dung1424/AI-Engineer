import math

from call_notes.domain.errors import AppError
from call_notes.domain.schemas import ReportContent


def validate_segments(segments, duration):
    if len(segments) > 160:
        raise AppError("too_many_segments", "Bản chép vượt 160 đoạn của bản local.", 422)
    seen = set()
    previous = -1.0
    for segment in segments:
        start, end = segment["start"], segment["end"]
        if (
            segment["id"] in seen
            or not isinstance(segment["id"], int)
            or not math.isfinite(start)
            or not math.isfinite(end)
            or not 0 <= start < end <= duration + 0.05
            or start < previous
            or not segment["text"].strip()
            or len(segment["text"]) > 1400
        ):
            raise AppError(
                "invalid_segments", "Đoạn chép lời hoặc mốc thời gian không hợp lệ.", 422
            )
        seen.add(segment["id"])
        previous = start
    if sum(len(segment["text"]) for segment in segments) > 18000:
        raise AppError("transcript_too_long", "Bản chép vượt giới hạn 18.000 ký tự.", 422)
    return segments


def _check_citation(citation, sources):
    if citation.segment_id not in sources or citation.quote not in sources[citation.segment_id]:
        raise AppError("invalid_citation", "Dẫn nguồn không khớp nguyên văn bản chép.", 422)


def validate_report(content, segments):
    report = ReportContent.model_validate(content)
    sources = {segment["id"]: segment["text"] for segment in segments}
    for point in [*report.key_points, *report.decisions, *report.actions]:
        quotes = []
        for citation in point.citations:
            _check_citation(citation, sources)
            quotes.append(citation.quote)
        for field in ("assignee", "due"):
            value = getattr(point, field, None)
            if value is not None and not any(value in quote for quote in quotes):
                raise AppError(
                    "unsupported_detail", "Người phụ trách/hạn chưa có trong đoạn dẫn.", 422
                )
    if report.agent_scorecard is not None:
        for criterion in report.agent_scorecard.criteria:
            if criterion.score > criterion.max_score:
                raise AppError(
                    "invalid_qa_score", "Điểm tiêu chí QA không được vượt điểm tối đa.", 422
                )
            for citation in criterion.citations:
                _check_citation(citation, sources)
        for violation in report.agent_scorecard.fatal_violations:
            for citation in violation.citations:
                _check_citation(citation, sources)
        if report.agent_scorecard.fatal_violations and report.agent_scorecard.total_score != 0:
            raise AppError(
                "invalid_qa_score", "Khi có vi phạm điểm liệt, tổng điểm QA phải bằng 0.", 422
            )
    if report.customer_sentiment is not None:
        for signal in report.customer_sentiment.signals:
            if signal.segment_id not in sources or signal.quote not in sources[signal.segment_id]:
                raise AppError(
                    "invalid_citation", "Trích dẫn cảm xúc không khớp nguyên văn bản chép.", 422
                )
    return report.model_dump()
