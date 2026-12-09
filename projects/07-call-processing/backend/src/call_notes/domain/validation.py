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


def validate_report(content, segments):
    report = ReportContent.model_validate(content)
    sources = {segment["id"]: segment["text"] for segment in segments}
    for point in [*report.key_points, *report.decisions, *report.actions]:
        quotes = []
        for citation in point.citations:
            if (
                citation.segment_id not in sources
                or citation.quote not in sources[citation.segment_id]
            ):
                raise AppError("invalid_citation", "Dẫn nguồn không khớp nguyên văn bản chép.", 422)
            quotes.append(citation.quote)
        for field in ("assignee", "due"):
            value = getattr(point, field, None)
            if value is not None and not any(value in quote for quote in quotes):
                raise AppError(
                    "unsupported_detail", "Người phụ trách/hạn chưa có trong đoạn dẫn.", 422
                )
    return report.model_dump()
