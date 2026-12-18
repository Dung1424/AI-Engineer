from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from recommendation.domain.profile import signal_weight
from recommendation.domain.ranking import recommend, similar_items
from recommendation.providers.model import RecommendationModel


def fixture():
    items = [
        {
            "id": "seed",
            "title": "Nguồn",
            "category": "a",
            "category_label": "Chủ đề A",
            "tags": ["vector"],
            "minutes": 5,
            "level": "Cơ bản",
        },
        {
            "id": "new",
            "title": "Mới",
            "category": "a",
            "category_label": "Chủ đề A",
            "tags": ["vector"],
            "minutes": 6,
            "level": "Cơ bản",
        },
        {
            "id": "popular",
            "title": "Phổ biến",
            "category": "b",
            "category_label": "Chủ đề B",
            "tags": ["khác"],
            "minutes": 7,
            "level": "Trung cấp",
        },
        {
            "id": "dup_a",
            "title": "Trùng A",
            "category": "a",
            "category_label": "Chủ đề A",
            "tags": ["vector"],
            "minutes": 5,
            "level": "Cơ bản",
        },
    ]
    model = RecommendationModel(
        [item["id"] for item in items],
        np.array(
            [
                [1.0, 0.9, 0.1, 0.88],
                [0.9, 1.0, 0.2, 0.96],
                [0.1, 0.2, 1.0, 0.15],
                [0.88, 0.96, 0.15, 1.0],
            ]
        ),
        np.array(
            [
                [0.0, 0.0, 0.4, 0.0],
                [0.0, 0.0, 0.0, 0.0],
                [0.4, 0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.0],
            ]
        ),
        np.array(
            [
                [3, 0, 2, 0],
                [0, 0, 0, 0],
                [2, 0, 4, 0],
                [0, 0, 0, 0],
            ]
        ),
        np.array([3, 0, 4, 0]),
        "test",
        4,
        8,
        "2026-02-01",
    )
    return model, items


def test_content_finds_cold_item_and_evidence_matches_seed():
    model, items = fixture()
    result = recommend(model, items, [{"item_id": "seed", "liked": True}], "content", None, True, 5)
    top = result["results"][0]
    assert top["item_id"] == "new"
    assert top["score"] == pytest.approx(0.9)
    assert top["evidence"]["content"]["shared_tags"] == ["vector"]
    assert top["evidence"]["community_users"] == 0


def test_calibrated_hybrid_rescues_cold_item_over_unrelated_popular():
    model, items = fixture()
    result = recommend(
        model,
        items,
        [{"item_id": "seed", "liked": True}],
        "hybrid",
        None,
        True,
        5,
        diversity_lambda=1.0,
    )
    # Bài mới ("new") không còn bị phạt vì thiếu tương tác cộng đồng -> xếp trên bài phổ biến lạc đề!
    assert result["results"][0]["item_id"] == "new"
    assert result["results"][0]["evidence"]["cold_item_adaptive"] is True
    by_id = {row["item_id"]: row for row in result["results"]}
    assert by_id["popular"]["evidence"]["collaborative"]["cooccurrence"] == 2


def test_negative_affinity_penalizes_items_similar_to_hidden():
    model, items = fixture()
    without_hide = recommend(
        model,
        items,
        [{"item_id": "seed", "liked": True}],
        "hybrid",
        None,
        True,
        5,
        diversity_lambda=1.0,
    )
    with_hide = recommend(
        model,
        items,
        [{"item_id": "seed", "liked": True}, {"item_id": "dup_a", "hidden": True}],
        "hybrid",
        None,
        True,
        5,
        policy={"negative_penalty": 0.65, "cold_item_boost": 0.0},
        diversity_lambda=1.0,
    )
    score_before = next(r["score"] for r in without_hide["results"] if r["item_id"] == "new")
    score_after = next(r["score"] for r in with_hide["results"] if r["item_id"] == "new")
    assert score_after < score_before
    pen = next(
        r["evidence"]["negative_penalty"] for r in with_hide["results"] if r["item_id"] == "new"
    )
    assert pen > 0.5


def test_mmr_diversity_promotes_diverse_second_slot():
    model, items = fixture()
    # Không MMR: slot 1 là "new", slot 2 là "dup_a" (rất giống "new", cosine 0.96).
    pure = recommend(
        model,
        items,
        [{"item_id": "seed", "liked": True}],
        "hybrid",
        None,
        True,
        2,
        diversity_lambda=1.0,
    )
    # Bật MMR (lambda=0.55): slot 2 đẩy "popular" lên để tăng đa dạng!
    diverse = recommend(
        model,
        items,
        [{"item_id": "seed", "liked": True}],
        "hybrid",
        None,
        True,
        2,
        diversity_lambda=0.55,
    )
    assert [r["item_id"] for r in pure["results"]] == ["new", "dup_a"]
    assert [r["item_id"] for r in diverse["results"]] == ["new", "popular"]
    assert diverse["intra_list_diversity"] > pure["intra_list_diversity"]


def test_onboarding_and_item_to_item_similar():
    model, items = fixture()
    onboard = recommend(model, items, [], "hybrid", None, True, 3, preferred_categories=["a"])
    assert onboard["fallback_reason"] == "onboarding_topics"
    assert onboard["results"][0]["evidence"]["onboarding_match"] is True
    assert items[model.ids.index(onboard["results"][0]["item_id"])]["category"] == "a"

    sim = similar_items(model, items, "seed", top_k=2)
    assert [r["item_id"] for r in sim] == ["new", "dup_a"]


def test_missing_channel_renormalizes_and_no_zero_score_padding():
    model, items = fixture()
    result = recommend(model, items, [{"item_id": "seed", "liked": True}], "hybrid", "a", True, 5)
    assert result["active_weights"] == {"content": 1, "collaborative": 0, "popular": 0}
    assert set(row["item_id"] for row in result["results"]) == {"new", "dup_a"}
    empty = recommend(model, items, [], "popular", "a", True, 5)
    assert all(row["score"] > 0 for row in empty["results"])


def test_signal_policy_cap_hide_unlike_and_recency_decay():
    assert signal_weight({"views": 99, "liked": True}) == 7
    assert signal_weight({"views": 3, "liked": True, "hidden": True}) == 0
    assert signal_weight({"views": 0, "liked": False}) == 0
    now = datetime(2026, 3, 1, tzinfo=timezone.utc)
    recent = signal_weight(
        {"views": 1, "liked": True, "updated_at": now.isoformat()},
        now=now,
        half_life_days=14.0,
    )
    old = signal_weight(
        {"views": 1, "liked": True, "updated_at": (now - timedelta(days=28)).isoformat()},
        now=now,
        half_life_days=14.0,
    )
    assert recent == pytest.approx(5.0)
    assert old < recent and old >= 5.0 * 0.35
