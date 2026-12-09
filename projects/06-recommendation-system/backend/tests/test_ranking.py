import numpy as np
import pytest

from recommendation.domain.profile import signal_weight
from recommendation.domain.ranking import recommend
from recommendation.providers.model import RecommendationModel


def fixture():
    items = [
        {"id": "seed", "title": "Nguồn", "category": "a", "tags": ["vector"]},
        {"id": "new", "title": "Mới", "category": "a", "tags": ["vector"]},
        {"id": "popular", "title": "Phổ biến", "category": "b", "tags": ["khác"]},
    ]
    model = RecommendationModel(
        [item["id"] for item in items],
        np.array([[1, 0.9, 0.1], [0.9, 1, 0.2], [0.1, 0.2, 1]]),
        np.array([[0, 0, 0.4], [0, 0, 0], [0.4, 0, 0]]),
        np.array([[3, 0, 2], [0, 0, 0], [2, 0, 4]]),
        np.array([3, 0, 4]),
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


def test_hybrid_formula_is_not_a_probability():
    model, items = fixture()
    result = recommend(model, items, [{"item_id": "seed", "liked": True}], "hybrid", None, True, 5)
    by_id = {row["item_id"]: row for row in result["results"]}
    assert by_id["new"]["score"] == pytest.approx(0.55 * 0.9)
    assert by_id["popular"]["score"] == pytest.approx(0.55 * 0.1 + 0.35 * 0.4 + 0.1 * 1)
    assert by_id["popular"]["evidence"]["collaborative"]["cooccurrence"] == 2


def test_missing_channel_renormalizes_and_no_zero_score_padding():
    model, items = fixture()
    result = recommend(model, items, [{"item_id": "seed", "liked": True}], "hybrid", "a", True, 5)
    assert result["active_weights"] == {"content": 1, "collaborative": 0, "popular": 0}
    assert [row["item_id"] for row in result["results"]] == ["new"]
    empty = recommend(model, items, [], "popular", "a", True, 5)
    assert all(row["score"] > 0 for row in empty["results"])


def test_signal_policy_cap_hide_and_unlike():
    assert signal_weight({"views": 99, "liked": True}) == 7
    assert signal_weight({"views": 3, "liked": True, "hidden": True}) == 0
    assert signal_weight({"views": 0, "liked": False}) == 0
