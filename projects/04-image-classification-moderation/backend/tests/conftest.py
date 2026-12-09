import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from image_review.cli import initialize_database
from image_review.config import Settings
from image_review.domain.policy import evaluate
from image_review.domain.schemas import Analysis, Classification, Prediction, Quality, Safety
from image_review.main import create_app


def fixture_analysis():
    quality = Quality(
        width=640,
        height=427,
        brightness=100,
        contrast=35,
        sharpness=200,
        dark_fraction=0,
        bright_fraction=0,
    )
    classification = Classification(
        status="ready",
        model="test-provider",
        fingerprint="test-only",
        message="Kết quả giả lập để kiểm nghiệp vụ.",
        predictions=[Prediction(class_id=985, label="daisy", display_label="Hoa cúc", score=0.8)],
    )
    safety = Safety(
        status="not_configured", model="test-provider", message="Chưa đánh giá nội dung."
    )
    policy, signals, recommendation = evaluate(quality, classification, safety)
    return Analysis(
        quality=quality,
        classification=classification,
        safety=safety,
        policy=policy,
        signals=signals,
        recommendation=recommendation,
        duration_ms=1,
    )


class FakeAnalyzer:
    def run(self, data, canonical=False):
        output = io.BytesIO()
        Image.new("RGB", (640, 427), "green").save(output, format="JPEG")
        return output.getvalue(), fixture_analysis()


@pytest.fixture
def settings(tmp_path):
    value = Settings(
        _env_file=None,
        database_path=tmp_path / "lens.sqlite3",
        model_directory=tmp_path / "models",
        safety_directory=tmp_path / "safety",
        safety_enabled=False,
    )
    initialize_database(value)
    return value


@pytest.fixture
def app(settings):
    return create_app(settings, analyzer=FakeAnalyzer())


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
        yield value


def sample(client, sample_id="flower"):
    response = client.post("/api/v1/samples/" + sample_id, json={})
    assert response.status_code in {200, 201}, response.text
    return response.json()


def review_payload(image, **overrides):
    return {
        "revision": image["revision"],
        "decision": "approved",
        "reason": "Đã xem ảnh mẫu và tự kiểm tra nội dung.",
        "category": "Hoa",
        "inspected": True,
        **overrides,
    }
