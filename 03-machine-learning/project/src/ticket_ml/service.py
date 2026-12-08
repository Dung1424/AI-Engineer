"""Nạp một pipeline và thực hiện inference bằng đúng giao ước lúc train."""

from pathlib import Path

import numpy as np
import pandas as pd

from ticket_ml.artifacts import load_bundle
from ticket_ml.config import FEATURES
from ticket_ml.evaluation import positive_probabilities
from ticket_ml.schemas import PredictionRequest, PredictionResponse


class PredictionService:
    def __init__(self, artifact_path: Path):
        self.bundle = load_bundle(artifact_path)

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        values = {key: np.nan if value is None else value for key, value in request.model_dump().items()}
        frame = pd.DataFrame([values], columns=FEATURES)
        probability = float(positive_probabilities(self.bundle["pipeline"], frame)[0])
        threshold = float(self.bundle["threshold"])
        return PredictionResponse(needs_follow_up=int(probability >= threshold),
                                  predicted_probability=probability, threshold=threshold,
                                  model_version=self.bundle["model_version"])
