"""Baseline theo nhãn và bằng chứng; không đoán giá trị thiếu, không dùng LLM."""

import re
import unicodedata

from document_intake.domain.schemas import DocumentField, Evidence
from document_intake.domain.templates import TEMPLATES


def normalized_label(value):
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
        if not unicodedata.combining(char)
    ).strip()


def extract_fields(kind, pages):
    fields = []
    for key, label, required, aliases in TEMPLATES[kind]:
        field = DocumentField(key=key, label=label, required=required)
        for page in pages:
            for match in re.finditer(r"(?m)^([^\n:]{1,80}):[ \t]*([^\n]*)", page.text):
                if normalized_label(match[1]) not in {normalized_label(alias) for alias in aliases}:
                    continue
                value = match[2].strip()
                if not value:
                    continue
                start = match.start(2) + len(match[2]) - len(match[2].lstrip())
                end = start + len(value)
                line = next((line for line in page.lines if line.start <= start < line.end), None)
                field.evidence.append(
                    Evidence(
                        page=page.number,
                        start=start,
                        end=end,
                        quote=page.text[start:end],
                        ocr_score=line.score if line else None,
                    )
                )
        # Hai giá trị khác nhau: không chọn tùy ý, buộc người học đối chiếu.
        values = {item.quote for item in field.evidence}
        if len(values) == 1:
            field.suggested_value = field.value = next(iter(values))
        fields.append(field)
    return fields
