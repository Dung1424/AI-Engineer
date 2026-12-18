"""Xếp hạng 2 tầng chuẩn RecSys: Hiệu chỉnh theo kênh, Cold-Item, Negative Affinity, Onboarding và MMR Diversity."""

import numpy as np

from recommendation.domain.profile import signal_weight

CHANNELS = ("content", "collaborative", "popular")
HYBRID_WEIGHTS = {"content": 0.60, "collaborative": 0.30, "popular": 0.10}


def _normalize_channel(values: np.ndarray, eligible: list) -> np.ndarray:
    """Chuẩn hóa điểm theo từng kênh về [0, 1] trên tập ứng viên để tránh kênh điểm lớn đè kênh điểm nhỏ."""
    if not eligible:
        return np.zeros_like(values, dtype=float)
    peak = float(np.max(values[eligible]))
    if peak <= 1e-12:
        return np.zeros_like(values, dtype=float)
    return values / peak


def intra_list_diversity(indices: list, content_matrix: np.ndarray) -> float:
    """Đo độ đa dạng nội bộ (ILD): trung bình (1 - cosine_content) của mọi cặp trong top-k."""
    if len(indices) < 2:
        return 0.0
    total = 0.0
    pairs = 0
    for i in range(len(indices)):
        for j in range(i + 1, len(indices)):
            total += max(0.0, 1.0 - float(content_matrix[indices[i], indices[j]]))
            pairs += 1
    return round(total / max(1, pairs), 4)


def _mmr_rerank(
    candidates: list,
    scores: np.ndarray,
    content_matrix: np.ndarray,
    top_k: int,
    lam: float,
    ids: list,
):
    """Tầng 2 (Re-ranking): Lấy Top-120 ứng viên mạnh nhất rồi chạy MMR (<2 ms với 1.000+ bài)."""
    ranked_pool = sorted(candidates, key=lambda idx: (-float(scores[idx]), ids[idx]))
    if lam >= 0.999 or len(ranked_pool) <= 1:
        return ranked_pool[:top_k]

    remaining = ranked_pool[: max(120, top_k * 10)]
    selected = [remaining.pop(0)]
    while remaining and len(selected) < top_k:
        best_idx = None
        best_mmr = -1e9
        for cand in remaining:
            max_sim = max(float(content_matrix[cand, chosen]) for chosen in selected)
            mmr = lam * float(scores[cand]) - (1.0 - lam) * max_sim
            if mmr > best_mmr + 1e-12 or (
                abs(mmr - best_mmr) <= 1e-12 and ids[cand] < ids[best_idx]
            ):
                best_mmr = mmr
                best_idx = cand
        selected.append(best_idx)
        remaining.remove(best_idx)
    return selected


def recommend(
    model,
    items,
    states,
    mode,
    category,
    exclude_seen,
    top_k,
    *,
    preferred_categories=None,
    policy=None,
    diversity_lambda=None,
    now=None,
):
    cfg = policy or {}
    w_content = float(cfg.get("content_weight", HYBRID_WEIGHTS["content"]))
    w_cf = float(cfg.get("collaborative_weight", HYBRID_WEIGHTS["collaborative"]))
    w_pop = float(cfg.get("popular_weight", HYBRID_WEIGHTS["popular"]))
    w_sum = max(1e-9, w_content + w_cf + w_pop)
    hybrid_weights = {
        "content": w_content / w_sum,
        "collaborative": w_cf / w_sum,
        "popular": w_pop / w_sum,
    }
    neg_penalty = float(cfg.get("negative_penalty", 0.35))
    cold_boost = float(cfg.get("cold_item_boost", 0.08))
    half_life = float(cfg.get("recency_half_life_days", 0.0))
    lam = float(
        diversity_lambda if diversity_lambda is not None else cfg.get("diversity_lambda", 1.0)
    )
    pref_set = set(preferred_categories or [])

    by_state = {state["item_id"]: state for state in states}
    weights = np.zeros(len(items))
    hidden_indices = []
    eligible = []
    for position, item in enumerate(items):
        state = by_state.get(item["id"], {})
        weights[position] = signal_weight(state, now=now, half_life_days=half_life)
        if state.get("hidden"):
            hidden_indices.append(position)
            continue
        if state.get("liked"):
            continue
        if exclude_seen and state.get("views", 0) > 0:
            continue
        if category is not None and item["category"] != category:
            continue
        eligible.append(position)

    total = float(weights.sum())
    raw_scores = {
        "content": model.content @ weights / total if total else np.zeros(len(items)),
        "collaborative": model.collaborative @ weights / total if total else np.zeros(len(items)),
        "popular": model.popularity.astype(float),
    }

    # Hiệu chỉnh thang điểm theo kênh trong chế độ hybrid để chống kênh phổ biến/CF đè TF-IDF.
    scores = (
        {channel: _normalize_channel(raw_scores[channel], eligible) for channel in CHANNELS}
        if mode == "hybrid"
        else raw_scores
    )

    effective_mode = mode
    fallback_reason = None
    onboarding_active = False

    if mode != "popular" and not total:
        if pref_set and mode in {"hybrid", "content"}:
            # Cold-start người mới đã chọn chủ đề Onboarding -> cá nhân hóa ngay phiên đầu!
            onboarding_active = True
            effective_mode = mode
            fallback_reason = "onboarding_topics"
        else:
            effective_mode, fallback_reason = "popular", "cold_start"
    elif mode in {"content", "collaborative"} and not any(
        raw_scores[mode][index] > 1e-12 for index in eligible
    ):
        effective_mode, fallback_reason = "popular", "no_" + mode + "_signal"

    if onboarding_active:
        active = {"content": 0.0, "collaborative": 0.0, "popular": 1.0}
    elif effective_mode == "hybrid":
        active = {
            channel: weight
            for channel, weight in hybrid_weights.items()
            if any(scores[channel][index] > 1e-12 for index in eligible)
        }
        if not active:
            active = {"popular": 1.0}
        denominator = sum(active.values())
        active = {channel: active.get(channel, 0.0) / denominator for channel in CHANNELS}
        if active["popular"] == 1.0:
            effective_mode, fallback_reason = "popular", "no_personal_signal"
    else:
        active = {channel: float(channel == effective_mode) for channel in CHANNELS}

    combined = np.zeros(len(items), dtype=float)
    per_item_weights = {}
    penalties = np.zeros(len(items), dtype=float)

    for index in eligible:
        is_cold = int(model.counts[index]) == 0
        if onboarding_active:
            in_pref = items[index]["category"] in pref_set
            base_score = (0.65 if in_pref else 0.0) + 0.35 * float(raw_scores["popular"][index])
            if in_pref and is_cold:
                base_score += cold_boost
            combined[index] = base_score
            per_item_weights[index] = active
        elif effective_mode == "hybrid" and is_cold and scores["content"][index] > 1e-12:
            # Cold-Item Adaptive Weighting: bài mới chưa có tương tác cộng đồng không bị phạt vì CF/Pop = 0;
            # cộng boost mượt theo hàm đơn điệu để luôn giữ đúng thứ tự và không bị chạm trần 1.0 gây hòa giả.
            w_eff = {"content": 1.0, "collaborative": 0.0, "popular": 0.0}
            base_c = float(scores["content"][index])
            boost = cold_boost * (1.0 - base_c) if base_c >= 0.35 else 0.0
            combined[index] = base_c + boost
            per_item_weights[index] = w_eff
        else:
            combined[index] = sum(active[ch] * float(scores[ch][index]) for ch in CHANNELS)
            per_item_weights[index] = active

        # Negative Affinity Penalty: nếu người dùng đã ẩn bài tương tự -> giảm điểm nhẹ chủ đề đó.
        if hidden_indices and neg_penalty > 0 and effective_mode != "popular":
            max_neg_sim = max(float(model.content[index, h]) for h in hidden_indices)
            if max_neg_sim > 0.12:
                pen = neg_penalty * max_neg_sim
                penalties[index] = pen
                combined[index] = max(0.0, combined[index] - pen)

    positive_candidates = [index for index in eligible if combined[index] > 1e-12]
    ranked = _mmr_rerank(positive_candidates, combined, model.content, top_k, lam, model.ids)

    results = []
    for index in ranked:
        w_used = per_item_weights.get(index, active)
        components = {channel: float(scores[channel][index]) for channel in CHANNELS}
        contributions = {channel: components[channel] * w_used[channel] for channel in CHANNELS}
        is_cold = int(model.counts[index]) == 0
        evidence = {
            "community_users": int(model.counts[index]),
            "content": None,
            "collaborative": None,
            "negative_penalty": round(float(penalties[index]), 4),
            "cold_item_adaptive": bool(
                effective_mode == "hybrid" and is_cold and not onboarding_active
            ),
            "onboarding_match": bool(onboarding_active and items[index]["category"] in pref_set),
        }
        for channel, matrix in (("content", model.content), ("collaborative", model.collaborative)):
            terms = matrix[index] * weights
            seed = int(terms.argmax())
            if terms[seed] > 1e-12:
                evidence[channel] = {
                    "item_id": model.ids[seed],
                    "title": items[seed]["title"],
                    "similarity": float(matrix[index, seed]),
                    "signal_weight": float(weights[seed]),
                }
                if channel == "content":
                    evidence[channel]["shared_tags"] = sorted(
                        set(items[index]["tags"]) & set(items[seed]["tags"])
                    )
                else:
                    evidence[channel]["cooccurrence"] = int(model.cooccurrence[index, seed])

        if onboarding_active and items[index]["category"] in pref_set:
            reason = f"Thuộc chủ đề bạn đã chọn: {items[index]['category_label']}."
        else:
            primary = max(CHANNELS, key=lambda channel: contributions[channel])
            if primary == "content" and evidence["content"] is not None:
                if is_cold:
                    reason = (
                        f"Bài mới gần nội dung với “{evidence['content']['title']}” trong hồ sơ."
                    )
                else:
                    reason = (
                        f"Nội dung gần với “{evidence['content']['title']}” trong hồ sơ của bạn."
                    )
            elif primary == "collaborative" and evidence["collaborative"] is not None:
                value = evidence["collaborative"]
                reason = f"{value['cooccurrence']} hồ sơ mẫu cùng tương tác mục này và “{value['title']}”."
            else:
                reason = f"{evidence['community_users']} hồ sơ cộng đồng mẫu đã tương tác tài nguyên này."

        results.append(
            {
                "item_id": model.ids[index],
                "rank": len(results) + 1,
                "score": float(combined[index]),
                "is_cold_item": is_cold,
                "components": components,
                "contributions": contributions,
                "evidence": evidence,
                "reason": reason,
            }
        )

    return {
        "results": results,
        "requested_mode": mode,
        "effective_mode": effective_mode,
        "fallback_reason": fallback_reason,
        "active_weights": active,
        "diversity_lambda": lam,
        "intra_list_diversity": intra_list_diversity(ranked, model.content),
        "candidate_count": len(eligible),
        "positive_seeds": int((weights > 0).sum()),
        "hidden_count": len(hidden_indices),
        "profile_weight": float(total),
    }


def similar_items(model, items, source_id: str, top_k: int = 4) -> list:
    """Gợi ý Item-to-Item ('Tương tự bài này') kết hợp nội dung + cộng đồng cho màn hình đọc chi tiết."""
    if source_id not in model.ids:
        return []
    src = model.ids.index(source_id)
    src_cold = int(model.counts[src]) == 0
    scored = []
    for idx, item in enumerate(items):
        if idx == src:
            continue
        c_sim = float(model.content[src, idx])
        cf_sim = float(model.collaborative[src, idx])
        if src_cold or int(model.counts[idx]) == 0 or cf_sim <= 1e-12:
            score = c_sim
        else:
            score = 0.70 * c_sim + 0.30 * cf_sim
        if score <= 1e-12:
            continue
        shared = sorted(set(items[src]["tags"]) & set(item["tags"]))
        cooc = int(model.cooccurrence[src, idx])
        if cooc >= 2:
            reason = f"Cùng nội dung và có {cooc} hồ sơ cùng xem với bài này."
        elif shared:
            reason = f"Cùng chủ đề và nhãn: {', '.join(shared[:3])}."
        else:
            reason = f"Nội dung gần về mặt từ vựng ({item['category_label']})."
        scored.append(
            {
                "item_id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "category_label": item["category_label"],
                "minutes": item["minutes"],
                "level": item["level"],
                "score": round(score, 4),
                "shared_tags": shared,
                "reason": reason,
            }
        )
    scored.sort(key=lambda row: (-row["score"], row["item_id"]))
    return scored[:top_k]
