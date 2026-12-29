"""Citation Verifier độc lập (Deterministic — 0 AI): đối chiếu từng mã [S#] và độ khớp ngữ nghĩa với nguồn gốc."""

from __future__ import annotations

import re

from multi_agent_research.domain.schemas import (
    CitationIssue,
    CitationVerdict,
    DeepResearchReport,
    SourceItem,
)

CITATION_RE = re.compile(r"\[(S\d+)\]")
QUANT_CLAIM_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)?\s*(?:%|(?:\$|USD)\b|(?:tỷ|triệu|nghìn|GB|TB|ms|giây|lần|x)\b))",
    re.IGNORECASE,
)
WORD_RE = re.compile(r"[a-zA-ZÀ-ỹ0-9]{3,}")
STOPWORDS = {
    "các", "của", "cho", "với", "trong", "những", "được", "này", "theo", "từ", "đến",
    "trên", "khi", "nhưng", "hoặc", "nhiều", "hơn", "nhất", "cần", "phải", "đang",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "have", "has",
}


def _extract_keywords(text: str) -> set[str]:
    return {w.lower() for w in WORD_RE.findall(text) if w.lower() not in STOPWORDS}


def verify_deep_research_report(
    *,
    report: DeepResearchReport,
    sources: list[SourceItem],
    approve_threshold: int = 80,
) -> CitationVerdict:
    """Kiểm định 100% trích dẫn [S#] trong báo cáo Deep Research so với kho nguồn thật."""

    source_map = {s.source_id: s for s in sources}
    source_keywords = {
        s.source_id: _extract_keywords(f"{s.title} {s.snippet} {s.full_excerpt[:1400]}")
        for s in sources
    }

    all_blocks: list[str] = [report.executive_answer, *report.key_takeaways]
    for sec in report.sections:
        all_blocks.append(sec.content)
        all_blocks.extend(sec.key_points)

    full_text = "\n".join(b for b in all_blocks if b)
    found_tags = CITATION_RE.findall(full_text)
    valid_citations = sorted({t for t in found_tags if t in source_map})
    invalid_citations = sorted({t for t in found_tags if t not in source_map})

    issues: list[CitationIssue] = []
    unsupported_claims: list[str] = []

    # 1. Phát hiện mã nguồn ảo (không có trong kho nguồn thật)
    for bad in invalid_citations:
        issues.append(
            CitationIssue(
                issue_type="invalid_citation",
                severity="high",
                detail=f"Báo cáo viện dẫn mã [{bad}] nhưng không tồn tại trong kho nguồn đã thu thập.",
                fix_instruction=f"Xóa hoặc thay [{bad}] bằng mã nguồn hợp lệ đã thu thập ({', '.join(sorted(source_map.keys())[:6]) or 'không có'}).",
            )
        )

    # 2. Kiểm tra nhận định định lượng không gắn nguồn & đối chiếu độ khớp từ khóa câu <-> nguồn gốc
    checked_cited_sentences = 0
    matched_cited_sentences = 0

    for block in all_blocks:
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", block.strip()):
            sent = sentence.strip()
            if len(sent) < 16:
                continue
            tags = CITATION_RE.findall(sent)
            if QUANT_CLAIM_RE.search(sent) and not tags and sources:
                unsupported_claims.append(sent[:150])
                issues.append(
                    CitationIssue(
                        issue_type="ungrounded_claim",
                        severity="medium",
                        detail=f"Câu chứa số liệu nhưng thiếu mã nguồn [S#]: \"{sent[:110]}\"",
                        fix_instruction="Gắn mã nguồn [S#] tương ứng từ kho dữ liệu đã thu thập hoặc bỏ số liệu chưa kiểm chứng.",
                    )
                )

            valid_sent_tags = [t for t in tags if t in source_map]
            if valid_sent_tags:
                checked_cited_sentences += 1
                sent_kw = _extract_keywords(CITATION_RE.sub("", sent))
                union_src_kw: set[str] = set()
                for t in valid_sent_tags:
                    union_src_kw |= source_keywords.get(t, set())
                if not sent_kw or len(sent_kw & union_src_kw) >= 1:
                    matched_cited_sentences += 1
                else:
                    issues.append(
                        CitationIssue(
                            issue_type="weak_source_match",
                            severity="low",
                            detail=f"Câu gắn [{', '.join(valid_sent_tags)}] ít từ khóa trùng khớp với đoạn trích nguồn gốc: \"{sent[:95]}\"",
                            fix_instruction="Kiểm tra lại xem nguồn trích dẫn đã gắn đúng đoạn văn hay chưa.",
                        )
                    )

    # 3. Kiểm tra độ đầy đủ cấu trúc tối thiểu
    if len(report.sections) < 2:
        issues.append(
            CitationIssue(
                issue_type="structure_gap",
                severity="medium",
                detail=f"Báo cáo mới có {len(report.sections)} mục phân tích (cần tối thiểu 2 góc nhìn độc lập).",
                fix_instruction="Bổ sung ít nhất 2 phần phân tích ứng với các nhánh Subagent đã nghiên cứu.",
            )
        )
    if sources and not valid_citations:
        issues.append(
            CitationIssue(
                issue_type="ungrounded_claim",
                severity="high",
                detail="Báo cáo chưa gắn bất kỳ mã trích dẫn [S#] hợp lệ nào dù đã có kho nguồn.",
                fix_instruction="Gắn mã nguồn [S#] vào câu trả lời tổng quan và từng mục phân tích.",
            )
        )

    score = 100
    for iss in issues:
        if iss.severity == "high":
            score -= 22
        elif iss.severity == "medium":
            score -= 10
        else:
            score -= 4
    score = max(0, min(100, score))

    overlap_pct = (
        round((matched_cited_sentences / checked_cited_sentences) * 100.0, 1)
        if checked_cited_sentences > 0
        else (100.0 if not sources else 0.0)
    )
    decision = "APPROVE" if (score >= approve_threshold and not invalid_citations) else "REVISE"
    summary = (
        f"Đạt chuẩn trích dẫn ({score}/100) — đối chiếu thành công {len(valid_citations)} nguồn thật, tỷ lệ khớp ngữ cảnh {overlap_pct}%."
        if decision == "APPROVE"
        else f"Yêu cầu chỉnh sửa ({score}/100) — phát hiện {len(invalid_citations)} mã nguồn ảo và {len(unsupported_claims)} nhận định thiếu nguồn."
    )

    return CitationVerdict(
        version=report.version,
        decision=decision,
        grounding_score=score,
        valid_citations=valid_citations,
        invalid_citations=invalid_citations,
        unsupported_claims=unsupported_claims[:5],
        claim_overlap_pct=overlap_pct,
        issues=issues,
        summary=summary,
    )
