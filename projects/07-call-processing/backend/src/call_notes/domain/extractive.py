"""Baseline trích nguyên văn; nhãn việc/quyết định chỉ là tín hiệu từ khóa để người dùng kiểm."""

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from call_notes.domain.validation import validate_report

ACTION = re.compile(r"\b(sẽ|vui lòng|gửi|kiểm tra|liên hệ|will|please|send|follow up)\b", re.I)
DECISION = re.compile(r"\b(thống nhất|đồng ý|chốt|agreed|confirmed|agree)\b", re.I)


def point(segment, action=False):
    quote = segment["text"][:450].strip()
    data = {"text": quote, "citations": [{"segment_id": segment["id"], "quote": quote}]}
    if action:
        data.update(assignee=None, due=None)
    return data


def summarize(segments):
    eligible = [segment for segment in segments if len(segment["text"].strip()) >= 4]
    if not eligible:
        return validate_report(
            {
                "key_points": [],
                "decisions": [],
                "actions": [],
                "warnings": ["Bản chép chưa có nội dung đủ để trích đoạn."],
            },
            segments,
        )
    try:
        matrix = TfidfVectorizer(strip_accents="unicode").fit_transform(
            [s["text"] for s in eligible]
        )
        centrality = np.asarray(matrix @ np.asarray(matrix.mean(axis=0)).ravel()).ravel()
        indices = sorted(sorted(range(len(eligible)), key=lambda i: (-centrality[i], i))[:3])
    except ValueError:
        indices = list(range(min(3, len(eligible))))
    result = {
        "key_points": [point(eligible[i]) for i in indices],
        "decisions": [point(s) for s in eligible if DECISION.search(s["text"])][:4],
        "actions": [point(s, action=True) for s in eligible if ACTION.search(s["text"])][:6],
        "warnings": [
            "Baseline trích đoạn nguyên văn, giữ ngôn ngữ nguồn; nhãn việc/quyết định dựa từ khóa, cần đối chiếu âm thanh."
        ],
    }
    return validate_report(result, segments)
