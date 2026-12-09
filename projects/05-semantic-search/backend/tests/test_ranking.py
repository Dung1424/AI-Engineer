import numpy as np
import pytest

from semantic_search.domain.errors import AppError
from semantic_search.domain.ranking import normalize, rank


def test_cosine_normalization_and_group_max():
    entries = [
        {"asset_id": "a", "vector": [2, 0], "snippet": "best"},
        {"asset_id": "a", "vector": [1, 1], "snippet": "other"},
        {"asset_id": "b", "vector": [1, 1], "snippet": "second"},
        {"asset_id": "c", "vector": [-1, 0], "snippet": "opposite"},
    ]
    result = rank([10, 0], entries, 2, 0)
    assert len(result) == 2
    assert result[0] == {"asset_id": "a", "snippet": "best", "score": 1.0}
    assert result[1]["score"] == pytest.approx(1 / np.sqrt(2))
    assert "vector" not in result[1]
    assert rank([1, 0], entries, 10, 0.9, "a") == []


@pytest.mark.parametrize("vector", [[0, 0], [float("nan"), 1], [float("inf"), 0], [[1, 0]], []])
def test_reject_invalid_vectors(vector):
    with pytest.raises(AppError):
        normalize(vector, 2)


def test_dimension_mismatch_is_not_a_score():
    with pytest.raises(AppError):
        rank([1, 0], [{"asset_id": "x", "vector": [1, 0, 0]}], 1, -1)
