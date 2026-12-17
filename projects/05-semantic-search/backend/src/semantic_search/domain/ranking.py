"""Xếp hạng Vectorized NumPy Cosine + BM25 tiếng Việt + Reciprocal Rank Fusion (RRF) và lọc Tag."""

import math
import re
import unicodedata
from collections import Counter

import numpy as np

from semantic_search.domain.errors import AppError

VI_STOPWORDS = {
    "và",
    "là",
    "của",
    "có",
    "được",
    "cho",
    "với",
    "trong",
    "này",
    "đó",
    "một",
    "các",
    "những",
    "thì",
    "ở",
    "khi",
    "để",
    "không",
    "bị",
    "tôi",
    "bạn",
    "mình",
    "như",
    "thế",
    "nào",
    "rồi",
    "hay",
    "hoặc",
    "về",
    "từ",
    "đến",
    "tại",
    "ra",
    "vào",
    "lại",
    "làm",
    "sao",
    "va",
    "la",
    "cua",
    "co",
    "duoc",
    "voi",
    "nay",
    "mot",
    "cac",
    "nhung",
    "thi",
    "khong",
    "toi",
    "ban",
    "minh",
    "nhu",
    "the",
    "nao",
    "roi",
    "hoac",
    "ve",
    "tu",
    "den",
    "tai",
    "lai",
    "lam",
}


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def tokenize(text: str, drop_stopwords: bool = True) -> list:
    raw = re.findall(r"[^\W_]+", (text or "").lower(), flags=re.UNICODE)
    tokens = [tok for tok in raw if len(tok) >= 2]
    if drop_stopwords:
        filtered = [tok for tok in tokens if tok not in VI_STOPWORDS]
        if filtered:
            tokens = filtered
    return tokens


def tokenize_with_folded(text: str) -> list:
    base = tokenize(text, drop_stopwords=True)
    result = list(base)
    for tok in base:
        folded = strip_accents(tok)
        if folded != tok:
            result.append(folded)
    return result


def normalize(vector, dimension=None):
    values = np.asarray(vector, dtype=np.float32)
    if values.ndim != 1 or (dimension and len(values) != dimension):
        raise AppError("invalid_vector", "Chiều vector không khớp model.", 503)
    norm = float(np.linalg.norm(values))
    if not np.isfinite(values).all() or not np.isfinite(norm) or norm < 1e-8:
        raise AppError("invalid_vector", "Model trả về vector không hợp lệ.", 503)
    return values / norm


def _matches_tags(entry_tags, filter_tags) -> bool:
    if not filter_tags:
        return True
    have = {t.lower() for t in (entry_tags or [])}
    want = {t.lower() for t in filter_tags if t.strip()}
    return bool(want & have) if want else True


def _bm25_scores(query_text: str, docs: list, k1: float = 1.5, b: float = 0.75):
    q_tokens = tokenize_with_folded(query_text)
    if not q_tokens or not docs:
        return [0.0] * len(docs), [[] for _ in docs]
    q_unique = list(dict.fromkeys(q_tokens))
    doc_tokens = [tokenize_with_folded(text) for text in docs]
    n_docs = len(docs)
    avgdl = sum(len(d) for d in doc_tokens) / max(1, n_docs)
    df = Counter()
    for tokens in doc_tokens:
        for term in set(tokens):
            df[term] += 1

    scores = []
    matched_lists = []
    for tokens in doc_tokens:
        tf = Counter(tokens)
        dl = len(tokens)
        score = 0.0
        matched = []
        for term in q_unique:
            freq = tf.get(term, 0)
            if freq <= 0:
                continue
            matched.append(term)
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = freq + k1 * (1.0 - b + b * dl / max(1.0, avgdl))
            score += idf * (freq * (k1 + 1.0)) / max(1e-9, denom)
        scores.append(score)
        matched_lists.append(matched[:8])
    return scores, matched_lists


def _extract_display_terms(query_text: str, text: str) -> list:
    q_raw = tokenize(query_text, drop_stopwords=True)
    if not q_raw:
        return []
    doc_raw = set(tokenize(text, drop_stopwords=False))
    doc_folded = {strip_accents(tok) for tok in doc_raw}
    matched = []
    for tok in dict.fromkeys(q_raw):
        if tok in doc_raw or (len(tok) >= 3 and strip_accents(tok) in doc_folded):
            matched.append(tok)
    return matched[:6]


def rank(query, entries, top_k, min_score, excluded_id=None, filter_tags=None):
    """Xếp hạng thuần Dense Vector bằng phép nhân ma trận NumPy (vectorized)."""
    q_vec = normalize(query)
    filtered = [
        entry
        for entry in entries
        if entry["asset_id"] != excluded_id and _matches_tags(entry.get("tags"), filter_tags)
    ]
    if not filtered:
        return []

    matrix = np.vstack([normalize(entry["vector"], len(q_vec)) for entry in filtered])
    dots = np.clip(matrix @ q_vec, -1.0, 1.0)

    best = {}
    for entry, dot in zip(filtered, dots):
        score = float(dot)
        if score < min_score:
            continue
        previous = best.get(entry["asset_id"])
        if previous is None or score > previous["score"]:
            best[entry["asset_id"]] = {**entry, "score": score}
    ordered = sorted(best.values(), key=lambda item: (-item["score"], item["asset_id"]))[:top_k]
    return [
        {key: value for key, value in item.items() if key not in {"vector", "body"}}
        for item in ordered
    ]


def rank_hybrid(
    query_vec,
    query_text: str,
    entries,
    top_k: int,
    min_score: float,
    excluded_id=None,
    strategy: str = "hybrid",
    filter_tags=None,
    dense_weight: float = 0.65,
    lexical_weight: float = 0.35,
    min_bm25_override=None,
):
    """Kết hợp Vectorized Dense Cosine + BM25 Lexical qua Reciprocal Rank Fusion (RRF)."""
    if strategy == "dense" or not query_text.strip():
        return rank(
            query_vec, entries, top_k, min_score, excluded_id=excluded_id, filter_tags=filter_tags
        )

    filtered = [
        entry
        for entry in entries
        if entry["asset_id"] != excluded_id and _matches_tags(entry.get("tags"), filter_tags)
    ]
    if not filtered:
        return []

    q_vec = normalize(query_vec) if query_vec is not None else None
    if q_vec is not None:
        matrix = np.vstack([normalize(entry["vector"], len(q_vec)) for entry in filtered])
        dense_raw = [float(val) for val in np.clip(matrix @ q_vec, -1.0, 1.0)]
    else:
        dense_raw = [0.0] * len(filtered)

    # Xây văn bản lexical có tăng trọng số cho tiêu đề và thẻ (tags).
    doc_texts = []
    for entry in filtered:
        title = entry.get("title", "")
        tags = " ".join(entry.get("tags") or [])
        snippet = entry.get("snippet", "")
        doc_texts.append(f"{title} {title} {tags} {tags} {snippet}")

    bm25_raw, _ = _bm25_scores(query_text, doc_texts)
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0

    # Gộp nhiều đoạn về từng asset (giữ đoạn có điểm cao nhất).
    per_asset = {}
    for idx, entry in enumerate(filtered):
        aid = entry["asset_id"]
        d_score = dense_raw[idx]
        l_raw = bm25_raw[idx]
        l_norm = (l_raw / max_bm25) if max_bm25 > 0 else 0.0
        terms = _extract_display_terms(
            query_text,
            f"{entry.get('title', '')} {' '.join(entry.get('tags') or [])} {entry.get('snippet', '')}",
        )
        prev = per_asset.get(aid)
        candidate_key = (
            l_norm if strategy == "lexical" else (dense_weight * d_score + lexical_weight * l_norm)
        )
        if prev is None or candidate_key > prev["_key"]:
            per_asset[aid] = {
                **entry,
                "dense_score": d_score,
                "lexical_score": round(l_norm, 4),
                "matched_terms": terms,
                "_bm25_raw": l_raw,
                "_key": candidate_key,
            }

    items = list(per_asset.values())
    if strategy == "lexical":
        for item in items:
            item["score"] = item["lexical_score"]
        items = [it for it in items if it["_bm25_raw"] > 0 and it["score"] >= min_score]
        ordered = sorted(items, key=lambda it: (-it["score"], -it["dense_score"], it["asset_id"]))[
            :top_k
        ]
    else:
        # Tính thứ hạng RRF (k=20 để khác biệt rõ ở kho nhỏ và vừa) + điểm kết hợp trực quan.
        dense_order = {
            it["asset_id"]: r
            for r, it in enumerate(sorted(items, key=lambda x: -x["dense_score"]), start=1)
        }
        lex_candidates = [it for it in items if it["_bm25_raw"] > 0]
        lex_order = {
            it["asset_id"]: r
            for r, it in enumerate(sorted(lex_candidates, key=lambda x: -x["_bm25_raw"]), start=1)
        }
        rrf_k = 20.0
        max_rrf = (dense_weight + lexical_weight) / (rrf_k + 1.0)
        for item in items:
            aid = item["asset_id"]
            r_d = dense_order[aid]
            rrf = dense_weight / (rrf_k + r_d)
            if aid in lex_order:
                rrf += lexical_weight / (rrf_k + lex_order[aid])
            rrf_norm = rrf / max_rrf
            item["_rrf_norm"] = rrf_norm
            d_pos = max(0.0, item["dense_score"])
            if item["_bm25_raw"] > 0:
                # Chỉ cộng hưởng BM25 + RRF khi có khớp từ khóa thực sự (giúp từ khóa/mã kỹ thuật thắng dense sát nút).
                boosted = 0.72 * d_pos + 0.28 * item["lexical_score"] + 0.08 * rrf_norm
                item["score"] = round(float(min(1.0, boosted)), 4)
            else:
                # Không khớp từ khóa nào -> giữ nguyên điểm ngữ nghĩa thực, không độn điểm RRF ảo.
                item["score"] = round(float(d_pos), 4)

        def passes_cutoff(it):
            if min_bm25_override is not None and min_score > 0:
                # Lọc thông minh: đạt ngưỡng ngữ nghĩa thực HOẶC khớp từ khóa BM25 rõ ràng
                # (tránh trùng ngẫu nhiên 1 âm tiết tiếng Việt như "công" trong "công thức" vs "công trình").
                return it["dense_score"] >= min_score or (
                    it["_bm25_raw"] >= min_bm25_override
                    and it["dense_score"] >= 0.18
                    and (it["dense_score"] >= 0.24 or len(it.get("matched_terms") or []) >= 2)
                )
            return it["score"] >= min_score

        items = [it for it in items if passes_cutoff(it)]
        ordered = sorted(
            items,
            key=lambda it: (
                -it["score"],
                -it.get("_rrf_norm", 0.0),
                -it["dense_score"],
                it["asset_id"],
            ),
        )[:top_k]

    return [
        {
            key: value
            for key, value in item.items()
            if key not in {"vector", "body", "_bm25_raw", "_key", "_rrf_norm"}
        }
        for item in ordered
    ]
