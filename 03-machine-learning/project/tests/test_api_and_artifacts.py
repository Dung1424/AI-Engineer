import hashlib

from fastapi.testclient import TestClient
import joblib
import pytest

from ticket_ml.api import create_app
from ticket_ml.artifacts import load_bundle
from ticket_ml.schemas import PredictionRequest
from ticket_ml.service import PredictionService

REQUEST = {"message_length": 250, "previous_contacts": 2, "channel": "email", "customer_tier": "standard"}


def test_api_matches_offline_and_keeps_artifact(trained):
    path = trained["output"] / "model.joblib"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    offline = PredictionService(path).predict(PredictionRequest(**REQUEST)).model_dump()
    with TestClient(create_app(path)) as client:
        assert client.get("/health").status_code == 200
        for _ in range(3):
            response = client.post("/predict", json=REQUEST)
            assert response.status_code == 200
            assert response.json() == offline
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


def test_allowed_missing_values_use_saved_pipeline(trained):
    with TestClient(create_app(trained["output"] / "model.joblib")) as client:
        response = client.post("/predict", json={"channel": "email"})
        assert response.status_code == 200
        assert 0 <= response.json()["predicted_probability"] <= 1


@pytest.mark.parametrize("body", [
    {}, {**REQUEST, "message_length": -1}, {**REQUEST, "message_length": "250"},
    {**REQUEST, "previous_contacts": True}, {**REQUEST, "channel": "social"},
    {**REQUEST, "unexpected": "value"}, {**REQUEST, "previous_contacts": 1000},
])
def test_invalid_input_is_rejected(trained, body):
    with TestClient(create_app(trained["output"] / "model.joblib")) as client:
        assert client.post("/predict", json=body).status_code == 422


def test_missing_model_is_not_ready(tmp_path):
    with TestClient(create_app(tmp_path / "missing.joblib")) as client:
        assert client.get("/health").status_code == 503
        assert client.post("/predict", json=REQUEST).status_code == 503


@pytest.mark.parametrize("field,value", [("features", ["wrong"]), ("sklearn_version", "0.0"), ("threshold", 2.)])
def test_bundle_contract_rejects_incompatible_metadata(trained, tmp_path, field, value):
    path = tmp_path / "bad.joblib"
    joblib.dump({**trained["bundle"], field: value}, path)
    with pytest.raises(ValueError):
        load_bundle(path)
