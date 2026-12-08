import hashlib
import json

import numpy as np
import pytest

from ticket_ml.config import DATA_PATH, FEATURES, NUMERIC_FEATURES, TARGET
from ticket_ml.data import DatasetSplits, load_dataset, split_dataset
from ticket_ml.evaluation import positive_probabilities, select_threshold
from ticket_ml import training


@pytest.mark.parametrize("problem", ["duplicate", "missing_target", "bad_label", "negative", "extra_column"])
def test_dataset_contract(tmp_path, problem):
    frame = load_dataset(DATA_PATH)
    if problem == "duplicate":
        frame.loc[1, "ticket_id"] = frame.loc[0, "ticket_id"]
    elif problem == "missing_target":
        frame.loc[0, TARGET] = np.nan
    elif problem == "bad_label":
        frame.loc[0, TARGET] = 2
    elif problem == "negative":
        frame.loc[0, "previous_contacts"] = -1
    else:
        frame["future_result"] = 1
    path = tmp_path / "invalid.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        load_dataset(path)


def test_split_roles_and_ids():
    frame = load_dataset(DATA_PATH)
    splits = split_dataset(frame)
    groups = [set(getattr(splits, name)["ticket_id"]) for name in ["train", "validation", "test"]]
    assert [len(group) for group in groups] == [576, 192, 192]
    assert not groups[0] & groups[1] and not groups[0] & groups[2] and not groups[1] & groups[2]
    assert set.union(*groups) == set(frame["ticket_id"])


def test_preprocessing_fits_only_training_statistics(trained):
    preprocessing = trained["bundle"]["pipeline"].named_steps["preprocessing"]
    imputer = preprocessing.named_transformers_["numeric"].named_steps["imputer"]
    expected = trained["splits"].train[NUMERIC_FEATURES].median().to_numpy()
    np.testing.assert_allclose(imputer.statistics_, expected)
    before = imputer.statistics_.copy()
    future = trained["splits"].validation[FEATURES].copy()
    future["message_length"] = 10000
    future["channel"] = "social"
    assert np.isfinite(trained["bundle"]["pipeline"].predict_proba(future)).all()
    np.testing.assert_array_equal(imputer.statistics_, before)


def test_threshold_uses_validation(trained):
    splits = trained["splits"]
    scores = positive_probabilities(trained["bundle"]["pipeline"], splits.validation[FEATURES])
    threshold, choices = select_threshold(splits.validation[TARGET], scores)
    assert threshold == trained["bundle"]["threshold"]
    assert max(choices, key=lambda item: (item["f1"], item["precision"], item["threshold"]))["threshold"] == threshold


def test_changing_test_labels_does_not_change_selection(trained, monkeypatch):
    original = trained["splits"]
    report = trained["report"]
    def fixed_candidates(train):
        assert set(train["ticket_id"]) == set(original.train["ticket_id"])
        return (trained["bundle"]["pipeline"], report["selected_model"], report["best_parameters"],
                report["best_cv_ap"], report["candidates"])
    monkeypatch.setattr(training, "fit_candidates", fixed_candidates)
    changed_test = original.test.copy()
    changed_test[TARGET] = 1 - changed_test[TARGET]
    bundle, changed_report, *_ = training.train_and_evaluate(DatasetSplits(original.train, original.validation, changed_test))
    assert bundle["threshold"] == trained["bundle"]["threshold"]
    assert changed_report["best_parameters"] == report["best_parameters"]
    assert changed_report["test"]["average_precision"] != report["test"]["average_precision"]


def test_outputs_are_traceable(trained):
    output, report = trained["output"], trained["report"]
    assert report["dataset_sha256"] == hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    assert sum(sum(row) for row in report["test"]["confusion_matrix"]) == 192
    assert report["test_error_count"] > 0
    for name in ["report.json", "model.joblib", "errors.csv", "slice_metrics.csv", "split_manifest.csv", "model_card.md"]:
        assert (output / name).stat().st_size > 0
    assert json.loads((output / "report.json").read_text())["threshold"] == report["threshold"]
