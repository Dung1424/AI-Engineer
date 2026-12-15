"""Trích xuất Hybrid: quy tắc xác định kết hợp LLM structured output tham chiếu theo line_id."""

import re
import unicodedata

from document_intake.domain.errors import AppError
from document_intake.domain.schemas import DocumentField, Evidence, LineItem
from document_intake.domain.templates import DATE_KEYS, MONEY_KEYS, TEMPLATES
from document_intake.domain.validation import normalize_date, normalize_money

INVOICE_KEYWORDS = (
    "hoa don",
    "invoice",
    "ma so thue",
    "gtgt",
    "vat",
    "tien truoc thue",
    "tong thanh toan",
    "ben ban",
    "don vi ban",
)
CONTRACT_KEYWORDS = (
    "hop dong",
    "contract",
    "ben a",
    "ben b",
    "ngay ky",
    "ngay hieu luc",
    "dieu khoan",
    "cham dut",
    "gia tri hop dong",
)


def normalized_label(value: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
        if not unicodedata.combining(char)
    ).strip()


def build_numbered_lines(pages):
    """Đánh số từng dòng nguồn thật (L1..Ln) giữ nguyên page, start, end, ocr_score và box."""
    numbered = []
    for page in pages:
        if page.lines:
            for line in page.lines:
                if not line.text.strip():
                    continue
                numbered.append(
                    {
                        "id": f"L{len(numbered) + 1}",
                        "page": page.number,
                        "start": line.start,
                        "end": line.end,
                        "text": line.text,
                        "ocr_score": line.score,
                        "box": line.box,
                    }
                )
        else:
            offset = 0
            for raw in page.text.splitlines(keepends=True):
                stripped = raw.rstrip("\r\n")
                if stripped.strip():
                    leading = len(stripped) - len(stripped.lstrip())
                    start = offset + leading
                    end = start + len(stripped.strip())
                    numbered.append(
                        {
                            "id": f"L{len(numbered) + 1}",
                            "page": page.number,
                            "start": start,
                            "end": end,
                            "text": page.text[start:end],
                            "ocr_score": None,
                            "box": None,
                        }
                    )
                offset += len(raw)
    return numbered


def classify_document_rules(pages):
    """Tự nhận diện hóa đơn hay hợp đồng bằng từ khóa xác định trên toàn văn bản."""
    text = normalized_label("\n".join(page.text for page in pages))
    inv_hits = sum(1 for kw in INVOICE_KEYWORDS if kw in text)
    con_hits = sum(1 for kw in CONTRACT_KEYWORDS if kw in text)
    if inv_hits == 0 and con_hits == 0:
        return "invoice", "low"
    if inv_hits >= con_hits:
        gap = inv_hits - con_hits
        confidence = "high" if gap >= 2 else "medium"
        return "invoice", confidence
    gap = con_hits - inv_hits
    confidence = "high" if gap >= 2 else "medium"
    return "contract", confidence


def _evidence_for_span(page, start, end):
    line = next((item for item in page.lines if item.start <= start < item.end), None)
    return Evidence(
        page=page.number,
        start=start,
        end=end,
        quote=page.text[start:end],
        ocr_score=line.score if line else None,
        box=line.box if line else None,
    )


_QUALIFIER_PREFIX_RE = re.compile(
    r"^(?:người\s+mua|bên\s+mua|khách\s+hàng|người\s+bán|bên\s+bán|đơn\s+vị)\b", re.IGNORECASE
)


def _match_colonless_alias(line_text: str, sorted_aliases: list):
    """Khớp dòng OCR bị rớt dấu ':' khi đầu dòng trùng đúng một nhãn alias đã biết."""
    stripped = line_text.strip()
    if not stripped or ":" in stripped or "|" in stripped:
        return None
    words = stripped.split()
    for alias in sorted_aliases:
        alias_words = alias.split()
        if len(words) <= len(alias_words):
            continue
        candidate_prefix = normalized_label(" ".join(words[: len(alias_words)]))
        if candidate_prefix == alias:
            # Tìm vị trí bắt đầu phần giá trị ngay sau nhãn trong chuỗi gốc.
            pattern = (
                r"^\s*" + r"\s+".join(re.escape(w) for w in words[: len(alias_words)]) + r"\s+"
            )
            prefix_match = re.match(pattern, line_text)
            if prefix_match:
                value = line_text[prefix_match.end() :].strip()
                if value and not _QUALIFIER_PREFIX_RE.match(value):
                    return prefix_match.end(), value
    return None


def extract_fields(kind, pages):
    """Trích xuất theo nhãn xác định; hỗ trợ cả dòng có ':' và dòng OCR bị rớt dấu ':'."""
    fields = []
    for key, label, required, aliases in TEMPLATES[kind]:
        field = DocumentField(key=key, label=label, required=required)
        alias_set = {normalized_label(alias) for alias in aliases}
        sorted_aliases = sorted(alias_set, key=len, reverse=True)
        for page in pages:
            for match in re.finditer(r"(?m)^([^\n:]{1,80}):[ \t]*([^\n]*)", page.text):
                if normalized_label(match[1]) not in alias_set:
                    continue
                value = match[2].strip()
                if not value:
                    continue
                start = match.start(2) + len(match[2]) - len(match[2].lstrip())
                end = start + len(value)
                field.evidence.append(_evidence_for_span(page, start, end))
        if not field.evidence:
            for page in pages:
                offset = 0
                for raw in page.text.splitlines(keepends=True):
                    line_body = raw.rstrip("\r\n")
                    hit = _match_colonless_alias(line_body, sorted_aliases)
                    if hit is not None:
                        rel_start, value = hit
                        start = offset + rel_start
                        end = start + len(value)
                        field.evidence.append(_evidence_for_span(page, start, end))
                    offset += len(raw)
        # Hai giá trị khác nhau: không chọn tùy ý, buộc người dùng đối chiếu.
        values = {item.quote for item in field.evidence}
        if len(values) == 1:
            field.suggested_value = field.value = next(iter(values))
            field.source = "rules"
        fields.append(field)
    return fields


_PDF_ITEM_ROW_RE = re.compile(
    r"^\d{1,3}\s+(.+?)\s+(\d+(?:[.,]\d+)?)\s+(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s+"
    r"(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?:\s+(\d{1,2}%))?$"
)


def _is_line_item_header(text: str) -> bool:
    norm = normalized_label(text)
    has_desc = any(
        token in norm for token in ("ten hang", "hang hoa", "dich vu", "mo ta", "description")
    )
    has_money = any(token in norm for token in ("thanh tien", "don gia", "amount"))
    return has_desc and has_money


def extract_line_items_rules(pages):
    """Trích các dòng hàng hóa từ bảng '|' (TXT/MD/DOCX) hoặc dòng bảng tách khoảng trắng (PDF)."""
    items = []
    header_mode = None
    for page in pages:
        offset = 0
        for raw in page.text.splitlines(keepends=True):
            line = raw.rstrip("\r\n")
            stripped = line.strip()
            if "|" in stripped and not re.fullmatch(r"[| :—-]+", stripped):
                cells = [cell.strip() for cell in stripped.strip("|").split("|")]
                if _is_line_item_header(" ".join(cells)):
                    header_mode = "pipe"
                    offset += len(raw)
                    continue
                if header_mode == "pipe" and len(cells) >= 4:
                    # Bỏ cột STT nếu cột đầu chỉ là số thứ tự.
                    data_cells = (
                        cells[1:]
                        if re.fullmatch(r"\d{1,3}", cells[0]) and len(cells) >= 5
                        else cells
                    )
                    if len(data_cells) >= 4 and data_cells[0]:
                        start = offset + len(line) - len(line.lstrip())
                        end = start + len(stripped)
                        items.append(
                            LineItem(
                                description=data_cells[0][:300],
                                quantity=data_cells[1] or None,
                                unit_price=data_cells[2] or None,
                                amount=data_cells[3] or None,
                                tax_rate=data_cells[4]
                                if len(data_cells) >= 5 and data_cells[4]
                                else None,
                                evidence=[_evidence_for_span(page, start, end)],
                            )
                        )
            elif stripped and _is_line_item_header(stripped):
                header_mode = "space"
            elif header_mode == "space" and stripped:
                match = _PDF_ITEM_ROW_RE.match(stripped)
                if match:
                    start = offset + len(line) - len(line.lstrip())
                    end = start + len(stripped)
                    items.append(
                        LineItem(
                            description=match.group(1).strip()[:300],
                            quantity=match.group(2),
                            unit_price=match.group(3),
                            amount=match.group(4),
                            tax_rate=match.group(5) or None,
                            evidence=[_evidence_for_span(page, start, end)],
                        )
                    )
                elif ":" in stripped:
                    header_mode = None
            elif stripped == "" and header_mode:
                header_mode = None
            offset += len(raw)
    return items


def _comparable_value(key: str, value: str) -> str:
    cleaned = (value or "").strip()
    if key in MONEY_KEYS:
        for currency in ("VND", "USD"):
            try:
                return normalize_money(cleaned, currency)
            except ValueError:
                pass
    if key in DATE_KEYS:
        try:
            return normalize_date(cleaned)
        except ValueError:
            pass
    return normalized_label(cleaned)


def _evidence_from_line(line: dict, value: str = None) -> Evidence:
    """Ưu tiên tô sáng đúng đoạn giá trị bên trong dòng nguồn nếu khớp nguyên văn."""
    text = line["text"]
    start, end = line["start"], line["end"]
    if value and value.strip() and value.strip() in text:
        pos = text.index(value.strip())
        start = line["start"] + pos
        end = start + len(value.strip())
    return Evidence(
        page=line["page"],
        start=start,
        end=end,
        quote=text[start - line["start"] : end - line["start"]],
        ocr_score=line["ocr_score"],
        box=line["box"],
    )


def extract_document(requested_kind: str, pages, llm_extractor=None, mode: str = "hybrid"):
    """Điều phối phân loại và trích xuất kết hợp Quy tắc + LLM có căn cứ line_id."""
    numbered = build_numbered_lines(pages)
    line_map = {line["id"]: line for line in numbered}
    rule_kind, rule_conf = classify_document_rules(pages)
    meta = {
        "mode": mode,
        "llm_status": "skipped",
        "line_count": len(numbered),
    }

    llm_draft = None
    if mode == "hybrid" and llm_extractor is not None and llm_extractor.is_ready():
        try:
            llm_draft = llm_extractor.extract(requested_kind, numbered, observation=meta)
            meta["llm_status"] = "applied"
        except AppError as exc:
            if exc.code == "provider_auth_error":
                raise
            meta["llm_status"] = "fallback_rules"
            meta["llm_error_code"] = exc.code

    if llm_draft is not None:
        classified_kind = llm_draft.document_kind
        confidence = llm_draft.confidence
    else:
        classified_kind = rule_kind
        confidence = rule_conf

    resolved_kind = classified_kind if requested_kind == "auto" else requested_kind
    rule_fields = extract_fields(resolved_kind, pages)
    rule_items = extract_line_items_rules(pages) if resolved_kind == "invoice" else []

    if llm_draft is None:
        engine_tag = "rules-v2"
        return resolved_kind, classified_kind, confidence, rule_fields, rule_items, engine_tag, meta

    llm_by_key = {item.key: item for item in llm_draft.fields}
    ungrounded_count = 0
    for field in rule_fields:
        llm_item = llm_by_key.get(field.key)
        if llm_item is None or not (llm_item.value or "").strip():
            continue
        llm_value = llm_item.value.strip()
        valid_ids = [lid for lid in dict.fromkeys(llm_item.evidence_line_ids) if lid in line_map]
        if not valid_ids:
            # Không nhận giá trị LLM tự đoán khi thiếu mã dòng nguồn hợp lệ.
            ungrounded_count += 1
            continue
        llm_evidences = [_evidence_from_line(line_map[lid], llm_value) for lid in valid_ids]
        if field.value is None and not field.evidence:
            field.suggested_value = field.value = llm_value
            field.evidence = llm_evidences
            field.source = "llm"
        elif field.value is not None and _comparable_value(
            field.key, field.value
        ) == _comparable_value(field.key, llm_value):
            field.source = "hybrid_agreed"
            existing_spans = {(ev.page, ev.start, ev.end) for ev in field.evidence}
            for ev in llm_evidences:
                if (ev.page, ev.start, ev.end) not in existing_spans:
                    field.evidence.append(ev)
        else:
            # Quy tắc và LLM mâu thuẫn: giữ cả hai nguồn, để trống để người duyệt chọn.
            existing_spans = {(ev.page, ev.start, ev.end) for ev in field.evidence}
            for ev in llm_evidences:
                if (ev.page, ev.start, ev.end) not in existing_spans:
                    field.evidence.append(ev)
            field.value = None
            field.source = "none"

    meta["ungrounded_llm_fields"] = ungrounded_count

    final_items = rule_items
    if resolved_kind == "invoice" and llm_draft.line_items:
        grounded_items = []
        for raw_item in llm_draft.line_items:
            valid_ids = [
                lid for lid in dict.fromkeys(raw_item.evidence_line_ids) if lid in line_map
            ]
            if not valid_ids:
                continue
            grounded_items.append(
                LineItem(
                    description=raw_item.description.strip(),
                    quantity=(raw_item.quantity or "").strip() or None,
                    unit_price=(raw_item.unit_price or "").strip() or None,
                    amount=(raw_item.amount or "").strip() or None,
                    tax_rate=(raw_item.tax_rate or "").strip() or None,
                    evidence=[_evidence_from_line(line_map[lid]) for lid in valid_ids],
                )
            )
        if grounded_items and len(grounded_items) >= len(rule_items):
            final_items = grounded_items

    engine_tag = "hybrid-llm-v1"
    return resolved_kind, classified_kind, confidence, rule_fields, final_items, engine_tag, meta
