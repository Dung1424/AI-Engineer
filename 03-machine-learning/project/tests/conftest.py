import json

import pytest

from ticket_ml.artifacts import load_bundle
from ticket_ml.config import DATA_PATH
from ticket_ml.data import load_dataset, split_dataset
from ticket_ml.training import train_model


@pytest.fixture(scope="session")
def trained(tmp_path_factory):
    output = tmp_path_factory.mktemp("trained-ticket-model")
    report = train_model(DATA_PATH, output, plots=False)
    return {"output": output, "report": report, "bundle": load_bundle(output / "model.joblib"),
            "splits": split_dataset(load_dataset(DATA_PATH))}
