"""Giá trị nội bộ; không chứa session hoặc HTTP request."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ParsedDocument:
    filename: str
    format: str
    sha256: str
    pages: list[str]


@dataclass(frozen=True)
class EncodedCorpus:
    matrix: np.ndarray
    recipe: dict


@dataclass(frozen=True)
class QuerySnapshot:
    index_id: str
    corpus_revision: int
    recipe: dict
    matrix: np.ndarray
    chunks: list[dict]


@dataclass(frozen=True)
class Reservation:
    question_id: str
    attempt_token: str
    cached_result: object = None
