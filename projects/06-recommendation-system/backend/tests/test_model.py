import json
import shutil

import numpy as np
import pandas as pd
import pytest

from recommendation.config import Settings
from recommendation.providers.dataset import load_dataset
from recommendation.providers.model import fit_model, load_model, save_model


def test_future_interactions_do_not_change_fitted_model(tmp_path):
    directory = tmp_path / "data"
    shutil.copytree(Settings().data_directory, directory)
    before = load_dataset(directory)
    first = fit_model(before)
    events = pd.read_csv(directory / "community_events.csv")
    future = pd.to_datetime(events["occurred_at"], utc=True) >= pd.Timestamp(
        before.metadata["cutoff"]
    )
    events.loc[future, "item_id"] = "python-api"
    events.loc[future, "event_type"] = "view"
    events.to_csv(directory / "community_events.csv", index=False)
    after = load_dataset(directory)
    second = fit_model(after)
    assert before.fingerprint == after.fingerprint
    np.testing.assert_array_equal(first.collaborative, second.collaborative)
    np.testing.assert_array_equal(first.counts, second.counts)
    assert not before.future.equals(after.future)


def test_duplicate_community_events_do_not_inflate_popularity():
    dataset = load_dataset(Settings().data_directory)
    first = fit_model(dataset)
    dataset.training = pd.concat([dataset.training] * 4, ignore_index=True)
    repeated = fit_model(dataset)
    np.testing.assert_array_equal(first.counts, repeated.counts)
    np.testing.assert_array_equal(first.cooccurrence, repeated.cooccurrence)
    np.testing.assert_allclose(first.collaborative, repeated.collaborative)


def test_cold_items_are_zero_in_collaborative_but_have_content_features():
    dataset = load_dataset(Settings().data_directory)
    model = fit_model(dataset)
    cold = model.counts == 0
    assert cold.sum() == 6
    assert not model.collaborative[cold].any()
    assert (model.content[cold].sum(axis=1) > 1).all()
    assert (dataset.training["occurred_at"] < pd.Timestamp(model.cutoff)).all()
    assert (dataset.future["occurred_at"] >= pd.Timestamp(model.cutoff)).all()


def test_artifact_round_trip_checksum_and_source_revision(tmp_path):
    dataset = load_dataset(Settings().data_directory)
    path = tmp_path / "model.json"
    fitted = fit_model(dataset)
    save_model(fitted, path)
    loaded = load_model(path, dataset)
    np.testing.assert_array_equal(fitted.content, loaded.content)
    assert not loaded.content.flags.writeable
    dataset.fingerprint = "changed-source"
    with pytest.raises(ValueError):
        load_model(path, dataset)
    dataset.fingerprint = fitted.fingerprint
    payload = json.loads(path.read_text())
    payload["payload"]["content"][0][1] = 9
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="Checksum"):
        load_model(path, dataset)
