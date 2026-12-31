"""Xếp hạng Vectorized NumPy Cosine + BM25 tiếng Việt + Reciprocal Rank Fusion (RRF) và lọc Tag."""

import math
import re
import unicodedata
from collections import Counter

import numpy as np

from semantic_search.domain.errors import AppError
from semantic_search.domain.visual import color_similarity, dhash_similarity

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


def _matches_facets(entry, filter_tags=None, filter_category=None, filter_color=None) -> bool:
    if not _matches_tags(entry.get("tags"), filter_tags):
        return False
    if filter_category and filter_category.strip():
        want_cat = filter_category.strip().lower()
        have_cat = (entry.get("category") or "").strip().lower()
        if have_cat != want_cat:
            return False
    if filter_color and filter_color.strip():
        want_color = filter_color.strip().lower()
        meta = entry.get("visual_meta") or {}
        have_colors = {c.lower() for c in (meta.get("color_names") or [])}
        if want_color not in have_colors:
            return False
    return True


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


def _public_result_fields(item: dict) -> dict:
    meta = item.get("visual_meta") or {}
    out = {
        key: value
        for key, value in item.items()
        if key
        not in {
            "vector",
            "body",
            "visual_meta",
            "region",
            "_bm25_raw",
            "_key",
            "_rrf_norm",
            "_title_tag_hits",
            "_caption_score",
        }
    }
    if item.get("kind") == "image":
        if meta.get("palette"):
            out["palette"] = meta["palette"]
        if meta.get("color_names"):
            out["color_names"] = meta["color_names"]
        if meta.get("caption_vi") and not out.get("snippet"):
            out["snippet"] = meta["caption_vi"]
        if meta.get("ocr_text"):
            out["ocr_text"] = meta["ocr_text"]
        if item.get("region") and not out.get("matched_region"):
            out["matched_region"] = item["region"]
    return out


def rank(
    query,
    entries,
    top_k,
    min_score,
    excluded_id=None,
    filter_tags=None,
    filter_category=None,
    filter_color=None,
):
    """Xếp hạng thuần Dense Vector bằng phép nhân ma trận NumPy (vectorized)."""
    q_vec = normalize(query)
    filtered = [
        entry
        for entry in entries
        if entry["asset_id"] != excluded_id
        and _matches_facets(entry, filter_tags, filter_category, filter_color)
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
    return [_public_result_fields(item) for item in ordered]


def rank_hybrid(
    query_vec,
    query_text: str,
    entries,
    top_k: int,
    min_score: float,
    excluded_id=None,
    strategy: str = "hybrid",
    filter_tags=None,
    filter_category=None,
    filter_color=None,
    dense_weight: float = 0.65,
    lexical_weight: float = 0.35,
    min_bm25_override=None,
    extra_query_vecs=None,
    caption_scores=None,
):
    """Kết hợp Vectorized Dense Cosine (hỗ trợ Multi-Query Expansion & Dual-Space Caption MiniLM) + BM25 RRF."""
    if strategy == "dense" or not query_text.strip():
        return rank(
            query_vec,
            entries,
            top_k,
            min_score,
            excluded_id=excluded_id,
            filter_tags=filter_tags,
            filter_category=filter_category,
            filter_color=filter_color,
        )

    filtered = [
        entry
        for entry in entries
        if entry["asset_id"] != excluded_id
        and _matches_facets(entry, filter_tags, filter_category, filter_color)
    ]
    if not filtered:
        return []

    q_vec = normalize(query_vec) if query_vec is not None else None
    if q_vec is not None:
        matrix = np.vstack([normalize(entry["vector"], len(q_vec)) for entry in filtered])
        primary_dots = np.clip(matrix @ q_vec, -1.0, 1.0)
        if extra_query_vecs:
            # Multi-Query Expansion: lấy điểm khớp cao nhất giữa câu chính (1.0) và các góc nhìn mở rộng (0.95).
            best_dots = primary_dots.copy()
            for eq in extra_query_vecs:
                eq_norm = normalize(eq, len(q_vec))
                exp_dots = np.clip(matrix @ eq_norm, -1.0, 1.0) * 0.95
                best_dots = np.maximum(best_dots, exp_dots)
            dense_raw = [float(val) for val in best_dots]
        else:
            dense_raw = [float(val) for val in primary_dots]
    else:
        dense_raw = [0.0] * len(filtered)

    # Xây văn bản lexical có tăng trọng số cho tiêu đề, thẻ, danh mục, caption và chữ OCR trong ảnh.
    doc_texts = []
    for entry in filtered:
        title = entry.get("title", "")
        tags = " ".join(entry.get("tags") or [])
        category = entry.get("category") or ""
        snippet = entry.get("snippet", "")
        meta = entry.get("visual_meta") or {}
        caption = meta.get("caption_vi", "")
        ocr = meta.get("ocr_text", "")
        colors = " ".join(meta.get("color_names") or [])
        doc_texts.append(
            f"{title} {title} {tags} {tags} {category} {ocr} {ocr} {colors} {caption} {snippet}"
        )

    bm25_raw, _ = _bm25_scores(query_text, doc_texts)
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0

    # Gộp nhiều đoạn / nhiều vùng về từng asset (giữ đoạn/vùng có điểm cao nhất).
    per_asset = {}
    for idx, entry in enumerate(filtered):
        aid = entry["asset_id"]
        d_score = dense_raw[idx]
        l_raw = bm25_raw[idx]
        l_norm = (l_raw / max_bm25) if max_bm25 > 0 else 0.0
        meta = entry.get("visual_meta") or {}
        display_source = (
            f"{entry.get('title', '')} {' '.join(entry.get('tags') or [])} "
            f"{meta.get('caption_vi', '')} {meta.get('ocr_text', '')} {entry.get('snippet', '')}"
        )
        title_tag_source = (
            f"{entry.get('title', '')} {' '.join(entry.get('tags') or [])} "
            f"{entry.get('category', '')} {meta.get('ocr_text', '')}"
        )
        terms = _extract_display_terms(query_text, display_source)
        title_tag_hits = _extract_display_terms(query_text, title_tag_source)
        prev = per_asset.get(aid)
        candidate_key = (
            l_norm if strategy == "lexical" else (dense_weight * d_score + lexical_weight * l_norm)
        )
        if prev is None or candidate_key > prev["_key"]:
            per_asset[aid] = {
                **entry,
                "dense_score": round(d_score, 4),
                "lexical_score": round(l_norm, 4),
                "matched_terms": terms,
                "_title_tag_hits": len(title_tag_hits),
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
        cap_map = caption_scores or {}
        for item in items:
            aid = item["asset_id"]
            r_d = dense_order[aid]
            rrf = dense_weight / (rrf_k + r_d)
            if aid in lex_order:
                rrf += lexical_weight / (rrf_k + lex_order[aid])
            rrf_norm = rrf / max_rrf
            item["_rrf_norm"] = rrf_norm
            d_pos = max(0.0, item["dense_score"])
            cap_score = max(0.0, float(cap_map.get(aid, 0.0)))
            item["_caption_score"] = round(cap_score, 4)

            if item["_bm25_raw"] > 0:
                boosted = 0.72 * d_pos + 0.28 * item["lexical_score"] + 0.08 * rrf_norm
                if cap_score >= 0.42:
                    boosted = max(boosted, 0.45 * d_pos + 0.35 * cap_score + 0.20 * item["lexical_score"])
                item["score"] = round(float(min(1.0, boosted)), 4)
            elif cap_score >= 0.42 and d_pos >= 0.19:
                # Dual-Space Semantic Agreement (CLIP + MiniLM Caption tiếng Việt đồng thuận).
                item["score"] = round(float(min(1.0, 0.50 * d_pos + 0.50 * cap_score)), 4)
            else:
                item["score"] = round(float(d_pos), 4)

            if cap_map and item.get("kind") == "image":
                item["signals"] = {
                    "semantic": round(d_pos, 4),
                    "color": 0.0,
                    "dhash": 0.0,
                    "lexical": item["lexical_score"],
                    "caption_vi": round(cap_score, 4),
                }

        q_token_count = len(dict.fromkeys(tokenize(query_text, drop_stopwords=True)))

        def passes_cutoff(it):
            if min_bm25_override is not None and min_score > 0:
                if it["dense_score"] >= min_score:
                    return True
                is_img = it.get("kind") == "image"
                # Dual-Space Semantic Agreement: câu trừu tượng tiếng Việt (vd "thú cưng dễ thương") khớp mạnh ngữ nghĩa MiniLM + CLIP đồng thuận.
                if it.get("_caption_score", 0.0) >= 0.48 and it["dense_score"] >= 0.215:
                    return True
                # Truy vấn ngắn (1–2 từ như "biển", "giày", "EXAKTA") khớp trực tiếp tiêu đề / thẻ / OCR.
                exact_short_hit = (
                    q_token_count <= 2
                    and it.get("_title_tag_hits", 0) >= max(1, q_token_count)
                    and it["_bm25_raw"] >= min_bm25_override
                    and it["dense_score"] >= (0.20 if is_img else 0.16)
                )
                if exact_short_hit:
                    return True
                bm25_dense_floor = 0.22 if is_img else 0.18
                return (
                    it["_bm25_raw"] >= min_bm25_override
                    and it["dense_score"] >= bm25_dense_floor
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

    return [_public_result_fields(item) for item in ordered]


def rank_visual_multipath(
    query_vec,
    entries,
    top_k: int,
    min_score: float,
    *,
    query_dhash: str = "",
    query_color_hist=None,
    refine_text: str = "",
    excluded_id=None,
    filter_tags=None,
    filter_category=None,
    filter_color=None,
    feedback_map: dict = None,
):
    """Online Stage 2 — Truy hồi thị giác đa nhánh: Multi-Region CLIP + Màu HSV + dHash + Caption/OCR BM25 + Feedback."""
    q_vec = normalize(query_vec)
    filtered = [
        entry
        for entry in entries
        if entry["asset_id"] != excluded_id
        and _matches_facets(entry, filter_tags, filter_category, filter_color)
    ]
    if not filtered:
        return []

    matrix = np.vstack([normalize(entry["vector"], len(q_vec)) for entry in filtered])
    dots = np.clip(matrix @ q_vec, -1.0, 1.0)

    # Nhánh 1: Gộp đa vùng (Multi-Region) — áp nhẹ hệ số tin cậy theo kích thước vùng
    # để tránh một góc cắt nhỏ tình cờ trùng hình khối (vd: hình tròn) kéo ảnh không liên quan lên cao.
    region_discount = {
        "full": 1.0,
        "salient_main": 0.985,
        "center_focus": 0.96,
        "salient_sub": 0.92,
    }
    per_asset = {}
    for entry, dot in zip(filtered, dots):
        aid = entry["asset_id"]
        reg = entry.get("region") or {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]}
        raw_sem = max(0.0, float(dot))
        effective_sem = raw_sem * region_discount.get(reg.get("id", "full"), 0.95)
        prev = per_asset.get(aid)
        if prev is None or effective_sem > prev["semantic_score"]:
            per_asset[aid] = {
                **entry,
                "semantic_score": round(effective_sem, 4),
                "matched_region": reg,
            }

    items = list(per_asset.values())

    # Nhánh 4 (khi có chữ tinh chỉnh Multisearch): BM25 trên tiêu đề + tags + caption + OCR + tên màu.
    bm25_raw = [0.0] * len(items)
    max_bm25 = 0.0
    has_refine = bool((refine_text or "").strip())
    if has_refine:
        doc_texts = []
        for item in items:
            meta = item.get("visual_meta") or {}
            colors = " ".join(meta.get("color_names") or [])
            doc_texts.append(
                f"{item.get('title', '')} {item.get('title', '')} "
                f"{' '.join(item.get('tags') or [])} {item.get('category', '')} "
                f"{colors} {colors} {meta.get('caption_vi', '')} {meta.get('ocr_text', '')}"
            )
        bm25_raw, _ = _bm25_scores(refine_text, doc_texts)
        max_bm25 = max(bm25_raw) if bm25_raw else 0.0

    fb = feedback_map or {}
    scored = []
    for idx, item in enumerate(items):
        meta = item.get("visual_meta") or {}
        sem = item["semantic_score"]
        c_score = (
            color_similarity(query_color_hist, meta.get("color_hist"))
            if (query_color_hist and meta.get("color_hist"))
            else 0.0
        )
        d_score = (
            dhash_similarity(query_dhash, meta.get("dhash", ""))
            if (query_dhash and meta.get("dhash"))
            else 0.0
        )
        l_score = round((bm25_raw[idx] / max_bm25), 4) if (has_refine and max_bm25 > 0) else 0.0
        is_dup = d_score >= 0.88

        # Khử nhiễu nền ngẫu nhiên của dHash (2 ảnh bất kỳ luôn trùng ~50% bit ngẫu nhiên).
        # Chỉ tính thưởng dHash khi vượt hẳn ngưỡng cấu trúc thực (> 0.72).
        dhash_excess = max(0.0, (d_score - 0.72) / 0.28)
        # Màu sắc chỉ cộng hưởng nhẹ khi ảnh đã có độ tương đồng ngữ nghĩa nhất định,
        # tuyệt đối không để 2 ảnh khác chủ thể nhưng chung nền xanh/trắng bị độn điểm ảo.
        color_bonus = (0.08 * c_score) if (query_color_hist and meta.get("color_hist") and sem >= 0.62) else 0.0

        if has_refine:
            # Multisearch: chỉ cộng hưởng từ khóa khi có khớp BM25 thực sự.
            fused = sem + (0.22 * l_score if l_score > 0 else 0.0) + 0.5 * color_bonus + 0.05 * dhash_excess
        else:
            fused = 0.90 * sem + color_bonus + 0.10 * dhash_excess
            if sem >= 0.995 and c_score >= 0.99:
                fused = 1.0

        if is_dup:
            fused = max(fused, min(1.0, 0.55 * sem + 0.45 * d_score))

        # Vòng lặp phản hồi (Hard Positive / Hard Negative của cùng chữ ký truy vấn).
        verdict = fb.get(item["asset_id"])
        if verdict == "positive":
            fused = min(1.0, fused + 0.08)
        elif verdict == "negative":
            fused = max(0.0, fused - 0.15)

        fused = round(float(min(1.0, max(0.0, fused))), 4)

        # Bộ lọc sàn ngữ nghĩa nghiêm ngặt (khi không tắt lọc thủ công min_score < 0):
        # Ảnh không trùng dHash bắt buộc phải đạt ngưỡng ngữ nghĩa thực, tránh rác lọt qua.
        if min_score >= 0 and not is_dup:
            if has_refine:
                sem_ok = sem >= max(0.46, min_score - 0.04) or (l_score >= 0.55 and sem >= 0.38)
            else:
                sem_ok = sem >= min_score
            if not sem_ok or fused < min_score:
                continue

        # Sinh câu giải thích tức thì dựa trên tín hiệu thực (khi chưa bật VLM Re-rank).
        reasons = []
        if is_dup:
            reasons.append(f"Trùng bản gốc / cắt cúp (dHash {round(d_score * 100)}%)")
        reg_label = (item.get("matched_region") or {}).get("label", "Toàn ảnh")
        if reg_label != "Toàn ảnh":
            reasons.append(f"Khớp tại {reg_label} ({round(sem * 100)}%)")
        else:
            reasons.append(f"Ngữ nghĩa thị giác {round(sem * 100)}%")
        if c_score >= 0.72:
            reasons.append(f"Cùng tông màu ({round(c_score * 100)}%)")
        if has_refine and l_score >= 0.35:
            reasons.append("Khớp từ khóa tinh chỉnh")
        if verdict == "positive":
            reasons.append("Đã đánh dấu đúng món")

        terms = (
            _extract_display_terms(
                refine_text,
                f"{item.get('title', '')} {' '.join(item.get('tags') or [])} "
                f"{meta.get('caption_vi', '')} {meta.get('ocr_text', '')}",
            )
            if has_refine
            else []
        )

        item["score"] = fused
        item["dense_score"] = sem
        item["lexical_score"] = l_score
        item["matched_terms"] = terms
        item["is_near_duplicate"] = is_dup
        item["feedback"] = verdict
        item["signals"] = {
            "semantic": sem,
            "color": round(c_score, 4),
            "dhash": round(d_score, 4),
            "lexical": l_score,
        }
        item["explanation"] = " · ".join(reasons)
        scored.append(item)

    verdict_rank = {"positive": 0, None: 1, "negative": 2}
    ordered = sorted(
        scored,
        key=lambda it: (
            -it["score"],
            verdict_rank.get(it.get("feedback"), 1),
            -it["semantic_score"],
            it["asset_id"],
        ),
    )
    # Relative Margin Cutoff (chỉ khi lọc tự động / min_score > 0):
    # Nếu có ảnh khớp rất sát (>= 0.85), tự động cắt những ứng viên rớt quá sâu phía sau.
    if min_score > 0 and len(ordered) > 1 and ordered[0]["score"] >= 0.85:
        top_non_dup = [it for it in ordered if not it["is_near_duplicate"]]
        floor_rel = max(min_score, ordered[0]["score"] - 0.34)
        if not has_refine:
            ordered = [
                it
                for it in ordered
                if it["is_near_duplicate"] or it["score"] >= floor_rel or it is ordered[0]
            ]
        elif top_non_dup:
            ordered = [
                it
                for it in ordered
                if it["is_near_duplicate"]
                or it["lexical_score"] >= 0.45
                or it["score"] >= max(min_score, ordered[0]["score"] - 0.35)
            ]

    return [_public_result_fields(item) for item in ordered[:top_k]]
