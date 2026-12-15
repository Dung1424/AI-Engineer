"""Xếp hạng từ khóa BM25 tổng quát (unigram + bigram) và kết hợp RRF tại backend."""

import math
import re
import unicodedata
from collections import Counter

import numpy as np

STOP_WORDS = set(
    "toi minh ban cho hoi la cua va thi mot cac nhung voi ve nay do duoc trong "
    "hay hoac nhung ma khi neu tai den tu theo tren duoi".split()
)

TOKEN_PATTERN = re.compile(
    r"\d{1,2}:\d{2}"
    r"|[a-z]+(?:[-_][a-z0-9]+)+"
    r"|[a-z]+\d+[a-z0-9]*"
    r"|\d+[a-z]+[a-z0-9]*"
    r"|\d+(?:[.,]\d+)*"
    r"|[a-z]+"
)
CODE_TOKEN_PATTERN = re.compile(
    r"^(?:[a-z]+(?:[-_][a-z0-9]+)+|[a-z]+\d+[a-z0-9]*|\d+[a-z]+[a-z0-9]*|\d{1,2}:\d{2})$"
)


def normalize_text(text):
    """Bỏ dấu tiếng Việt và đưa về chữ thường để so khớp từ khóa ổn định."""
    return "".join(
        char
        for char in unicodedata.normalize("NFD", text.lower())
        if unicodedata.category(char) != "Mn"
    ).replace("đ", "d")


def unigrams(text):
    """Trả về các từ/mã đơn sau khi loại stop words."""
    normalized = normalize_text(text)
    return [
        match.group(0)
        for match in TOKEN_PATTERN.finditer(normalized)
        if match.group(0) not in STOP_WORDS
    ]


def tokens(text):
    """Tách từ khóa kèm bigram liền kề trong cùng mệnh đề, không hardcode theo miền dữ liệu."""
    normalized = normalize_text(text)
    matches = [
        match for match in TOKEN_PATTERN.finditer(normalized) if match.group(0) not in STOP_WORDS
    ]
    terms = [match.group(0) for match in matches]
    for left, right in zip(matches, matches[1:]):
        gap = normalized[left.end() : right.start()]
        if re.fullmatch(r"[ \t]+", gap):
            terms.append(f"{left.group(0)}_{right.group(0)}")
    return terms


def structured_query_tokens(question):
    """Các mã định danh hoặc mốc giờ chính xác có trong câu hỏi (ví dụ MAY-1003, 14:20)."""
    return {term for term in unigrams(question) if CODE_TOKEN_PATTERN.match(term)}


def lexical_scores(question, chunks):
    queries = set(tokens(question))
    bags = [
        Counter(tokens(chunk.get("section_path", "") + "\n" + chunk["text"])) for chunk in chunks
    ]
    lengths = [sum(bag.values()) for bag in bags]
    average = sum(lengths) / max(1, len(lengths))
    scores = np.zeros(len(chunks), dtype=float)
    for term in queries:
        frequency = sum(term in bag for bag in bags)
        if not frequency:
            continue
        idf = math.log(1 + (len(bags) - frequency + 0.5) / (frequency + 0.5))
        for position, bag in enumerate(bags):
            count = bag.get(term, 0)
            if count:
                norm = 1.2 * (1 - 0.75 + 0.75 * lengths[position] / max(1, average))
                scores[position] += idf * count * 2.2 / (count + norm)
    return scores


def lexical_match_flags(question, chunks, scores):
    """Xác định đoạn có khớp từ khóa/mã định danh đủ mạnh để không bị ngưỡng cosine thuần loại nhầm."""
    query_terms = set(unigrams(question))
    query_all = set(tokens(question))
    code_terms = structured_query_tokens(question)
    flags = [False] * len(chunks)
    if not query_terms:
        return flags
    for position, chunk in enumerate(chunks):
        if scores[position] <= 0:
            continue
        chunk_text = chunk.get("section_path", "") + "\n" + chunk["text"]
        chunk_terms = set(unigrams(chunk_text))
        if code_terms and code_terms.intersection(chunk_terms):
            flags[position] = True
            continue
        overlap_unigrams = len(query_terms.intersection(chunk_terms))
        overlap_all = len(query_all.intersection(tokens(chunk_text)))
        coverage = overlap_unigrams / max(1, len(query_terms))
        if (overlap_unigrams >= 2 and scores[position] >= 2.0) or (
            overlap_all >= 2 and coverage >= 0.5 and scores[position] >= 1.5
        ):
            flags[position] = True
    return flags


def fused_ranking(semantic, lexical, identifiers, limit=20):
    semantic_order = sorted(
        range(len(semantic)), key=lambda i: (-semantic[i], -lexical[i], identifiers[i])
    )
    lexical_order = sorted(range(len(lexical)), key=lambda i: (-lexical[i], identifiers[i]))
    merged = {}
    for scores, order in [(semantic, semantic_order), (lexical, lexical_order)]:
        for rank, position in enumerate(order[:limit], 1):
            if scores[position] > 0:
                merged[position] = merged.get(position, 0) + 1 / (60 + rank)
    return sorted(merged, key=lambda i: (-merged[i], -semantic[i], identifiers[i]))
