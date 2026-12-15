"""Chia theo mục, đoạn và câu; hỗ trợ tiêu đề Markdown và văn bản TXT/PDF."""

import bisect
import hashlib
import re

from document_rag.domain.schemas import ChunkData

MARKDOWN_HEADING_PATTERN = re.compile(r"(?m)^(#{1,6})[ \t]+(.+?)[ \t]*$")
PLAIN_LEVEL1_PATTERN = re.compile(
    r"^(?:Chương|Phần|Chapter|Part|Phụ lục|Appendix)\s+[0-9IVXLCDM]+(?:\s*[:.\-–—]\s*.{1,120})?$",
    re.IGNORECASE,
)
PLAIN_LEVEL2_PATTERN = re.compile(
    r"^(?:Mục|Section)\s+[0-9IVXLCDM]+(?:\.\d+)*(?:\s*[:.\-–—]\s*.{1,120})?$",
    re.IGNORECASE,
)
PLAIN_LEVEL3_PATTERN = re.compile(
    r"^(?:Điều|Article)\s+\d+(?:\.\d+)*(?:\s*[:.\-–—]\s*.{1,120})?$",
    re.IGNORECASE,
)
HIERARCHICAL_NUMBER_PATTERN = re.compile(r"^(\d+(?:\.\d+)+)\.?\s+(.{2,100})$")


def _is_all_caps_heading(line):
    """Nhận diện dòng tiêu đề in hoa đứng độc lập trong TXT/PDF."""
    if not 4 <= len(line) <= 90 or line[-1] in ".,;?!":
        return False
    letters = [char for char in line if char.isalpha()]
    return len(letters) >= 3 and all(char.isupper() for char in letters)


def _plain_heading_level(line):
    stripped = line.strip()
    if not stripped or len(stripped) > 140:
        return None
    if PLAIN_LEVEL1_PATTERN.match(stripped):
        return 1
    if PLAIN_LEVEL2_PATTERN.match(stripped):
        return 2
    if PLAIN_LEVEL3_PATTERN.match(stripped):
        return 3
    numbered = HIERARCHICAL_NUMBER_PATTERN.match(stripped)
    if numbered and stripped[-1] not in ",;":
        depth = numbered.group(1).count(".") + 1
        return min(depth + 1, 4)
    if _is_all_caps_heading(stripped):
        return 2
    return None


def heading_marks(text):
    markdown_matches = list(MARKDOWN_HEADING_PATTERN.finditer(text))
    stack, marks = [], []
    if markdown_matches:
        for match in markdown_matches:
            level = len(match[1])
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, match[2].strip()))
            marks.append((match.start(), " / ".join(item[1] for item in stack)[-500:]))
        return marks

    # Không có tiêu đề Markdown: nhận diện tiêu đề cấu trúc phổ biến của TXT/PDF.
    offset = 0
    for line in text.splitlines(keepends=True):
        level = _plain_heading_level(line)
        if level is not None:
            title = line.strip()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            marks.append((offset, " / ".join(item[1] for item in stack)[-500:]))
        offset += len(line)
    return marks


def section_path(text, start, end):
    marks = heading_marks(text)
    before = bisect.bisect_right([mark[0] for mark in marks], start) - 1
    paths = ([marks[before][1]] if before >= 0 else []) + [
        path for position, path in marks if start < position < end
    ]
    return " | ".join(dict.fromkeys(paths))[:700]


def _end_boundary(text, start, limit):
    minimum = start + max(80, (limit - start) // 2)
    for pattern in [r"\n[ \t]*\n", r"[.!?…][”’\"']?[ \t\n]+", r"\n", r"\s+"]:
        boundaries = [
            match.end()
            for match in re.finditer(pattern, text[start:limit])
            if start + match.end() >= minimum
        ]
        if boundaries:
            return start + boundaries[-1]
    return limit


def split_pages(document_id, title, sha256, pages, size=800, overlap=120):
    if not 200 <= size <= 1500 or not 0 <= overlap < size:
        raise ValueError("Kích thước chunk hoặc overlap không hợp lệ.")
    chunks = []
    for page_number, text in enumerate(pages, 1):
        sections = sorted(set([0, len(text)] + [position for position, _ in heading_marks(text)]))
        for left, right in zip(sections, sections[1:]):
            start = left
            while start < right:
                end = min(start + size, right)
                if end < right:
                    end = _end_boundary(text, start, end)
                piece = text[start:end]
                if piece.strip():
                    ordinal = len(chunks)
                    suffix = hashlib.sha256(piece.encode()).hexdigest()[:12]
                    chunks.append(
                        ChunkData(
                            id=f"{document_id}:{ordinal:04d}:{suffix}",
                            document_id=document_id,
                            title=title,
                            document_sha256=sha256,
                            page=page_number,
                            ordinal=ordinal,
                            start=start,
                            end=end,
                            text=piece,
                            section_path=section_path(text, start, end),
                        ).model_dump()
                    )
                if end == right:
                    break
                next_start = max(start + 1, end - overlap)
                # Không bắt đầu giữa một từ; overlap là giới hạn, không phải số ký tự bắt buộc.
                while next_start < end and not text[next_start - 1].isspace():
                    next_start += 1
                start = next_start
    return chunks
