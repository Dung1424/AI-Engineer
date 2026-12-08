"""Lớp HTTP mỏng; nạp artifact một lần trong lifespan, không train qua request."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

from ticket_ml.config import OUTPUT_DIR
from ticket_ml.schemas import PredictionRequest, PredictionResponse
from ticket_ml.service import PredictionService


def create_app(artifact_path=None) -> FastAPI:
    path = Path(artifact_path or os.environ.get("TICKET_ML_ARTIFACT", OUTPUT_DIR / "model.joblib"))

    @asynccontextmanager
    async def lifespan(application):
        application.state.predictor = PredictionService(path) if path.is_file() else None
        yield

    application = FastAPI(title="Dự báo ticket cần theo dõi", lifespan=lifespan)

    @application.get("/health")
    def health():
        if application.state.predictor is None:
            raise HTTPException(status_code=503, detail="Chưa có model; chạy ticket-ml-train trước.")
        return {"status": "ready", "model_version": application.state.predictor.bundle["model_version"]}

    @application.post("/predict", response_model=PredictionResponse)
    def predict(request: PredictionRequest):
        if application.state.predictor is None:
            raise HTTPException(status_code=503, detail="Chưa có model; chạy ticket-ml-train trước.")
        return application.state.predictor.predict(request)

    return application


app = create_app()
