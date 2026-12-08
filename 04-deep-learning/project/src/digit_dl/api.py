"""HTTP upload nhỏ, service nạp một lần; không train trong request."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from digit_dl.config import MAX_UPLOAD_BYTES, OUTPUT_DIR
from digit_dl.preprocessing import InvalidImageError, LargeImageError, UnsupportedImageError
from digit_dl.schemas import PredictionResponse
from digit_dl.service import PredictionService

def create_app(checkpoint_path=None):
    path = Path(checkpoint_path or os.environ.get("DIGIT_DL_CHECKPOINT", OUTPUT_DIR / "model.pt"))
    @asynccontextmanager
    async def lifespan(application):
        application.state.predictor = PredictionService(path) if path.is_file() else None
        yield
    application = FastAPI(title="Nhận diện ảnh chữ số", lifespan=lifespan)

    @application.get("/health")
    def health():
        if application.state.predictor is None:
            raise HTTPException(503, "Chưa có checkpoint; chạy digit-dl-train rồi khởi động lại API.")
        return {"status": "ready", "model_version": application.state.predictor.metadata["model_version"]}

    @application.post("/predict", response_model=PredictionResponse)
    async def predict(file: UploadFile = File(...)):
        try:
            if application.state.predictor is None:
                raise HTTPException(503, "Chưa có checkpoint.")
            content = await file.read(MAX_UPLOAD_BYTES + 1)
            if len(content) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "File vượt 2 MiB.")
            try:
                return application.state.predictor.predict_bytes(content)
            except UnsupportedImageError as exc:
                raise HTTPException(415, str(exc)) from exc
            except LargeImageError as exc:
                raise HTTPException(413, str(exc)) from exc
            except InvalidImageError as exc:
                raise HTTPException(422, str(exc)) from exc
        finally:
            await file.close()
    return application

app = create_app()
