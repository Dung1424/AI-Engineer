"""Xếp hạng và giải thích từ đúng thành phần đã góp vào điểm."""

import numpy as np

from recommendation.domain.profile import signal_weight

CHANNELS = ("content", "collaborative", "popular")
HYBRID_WEIGHTS = {"content": 0.55, "collaborative": 0.35, "popular": 0.10}


def recommend(model, items, states, mode, category, exclude_seen, top_k):
    by_state = {state["item_id"]: state for state in states}
    weights = np.zeros(len(items))
    eligible = []
    for position, item in enumerate(items):
        state = by_state.get(item["id"], {})
        weights[position] = signal_weight(state)
        if state.get("hidden") or state.get("liked"):
            continue
        if exclude_seen and state.get("views", 0) > 0:
            continue
        if category is not None and item["category"] != category:
            continue
        eligible.append(position)
    total = weights.sum()
    scores = {
        "content": model.content @ weights / total if total else np.zeros(len(items)),
        "collaborative": model.collaborative @ weights / total if total else np.zeros(len(items)),
        "popular": model.popularity,
    }
    effective_mode = mode
    fallback_reason = None
    if mode != "popular" and not total:
        effective_mode, fallback_reason = "popular", "cold_start"
    elif mode in {"content", "collaborative"} and not any(
        scores[mode][index] > 1e-12 for index in eligible
    ):
        effective_mode, fallback_reason = "popular", "no_" + mode + "_signal"
    if effective_mode == "hybrid":
        active = {
            channel: weight
            for channel, weight in HYBRID_WEIGHTS.items()
            if any(scores[channel][index] > 1e-12 for index in eligible)
        }
        if not active:
            active = {"popular": 1.0}
        denominator = sum(active.values())
        active = {channel: active.get(channel, 0) / denominator for channel in CHANNELS}
        if active["popular"] == 1:
            effective_mode, fallback_reason = "popular", "no_personal_signal"
    else:
        active = {channel: float(channel == effective_mode) for channel in CHANNELS}
    combined = sum(active[channel] * scores[channel] for channel in CHANNELS)
    ranked = sorted(
        (index for index in eligible if combined[index] > 1e-12),
        key=lambda index: (-float(combined[index]), model.ids[index]),
    )[:top_k]
    results = []
    for index in ranked:
        components = {channel: float(scores[channel][index]) for channel in CHANNELS}
        contributions = {channel: components[channel] * active[channel] for channel in CHANNELS}
        evidence = {
            "community_users": int(model.counts[index]),
            "content": None,
            "collaborative": None,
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
        primary = max(CHANNELS, key=lambda channel: contributions[channel])
        if primary == "content":
            reason = f"Nội dung gần với “{evidence['content']['title']}” trong hồ sơ của bạn."
        elif primary == "collaborative":
            value = evidence["collaborative"]
            reason = (
                f"{value['cooccurrence']} hồ sơ mẫu cùng tương tác mục này và “{value['title']}”."
            )
        else:
            reason = (
                f"{evidence['community_users']} hồ sơ cộng đồng mẫu đã tương tác tài nguyên này."
            )
        results.append(
            {
                "item_id": model.ids[index],
                "rank": len(results) + 1,
                "score": float(combined[index]),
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
        "candidate_count": len(eligible),
        "positive_seeds": int((weights > 0).sum()),
        "profile_weight": float(total),
    }
