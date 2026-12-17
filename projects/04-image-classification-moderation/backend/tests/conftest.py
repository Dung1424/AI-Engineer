import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from image_review.cli import initialize_database
from image_review.config import Settings
from image_review.domain.policy import compute_routing_lane, evaluate
from image_review.domain.schemas import Analysis, Quality, Safety
from image_review.main import create_app
from image_review.providers.phash import compute_dhash


def fixture_analysis(perceptual_hash="0123456789abcdef"):
    quality = Quality(
        width=640,
        height=427,
        brightness=100,
        contrast=35,
        sharpness=200,
        dark_fraction=0,
        bright_fraction=0,
    )
    safety = Safety(
        status="not_configured", model="test-provider", message="Chưa đánh giá nội dung."
    )
    policy, signals, recommendation, risk_score, priority, sensitive_blur = evaluate(
        quality, safety
    )
    routing_lane = compute_routing_lane(signals, risk_score, safety, None, policy=policy)
    return Analysis(
        quality=quality,
        safety=safety,
        perceptual_hash=perceptual_hash,
        policy=policy,
        signals=signals,
        recommendation=recommendation,
        routing_lane=routing_lane,
        risk_score=risk_score,
        priority=priority,
        sensitive_blur=sensitive_blur,
        duration_ms=1,
    )


class FakeAnalyzer:
    def run(self, data, canonical=False, policy=None):
        try:
            with Image.open(io.BytesIO(data)) as loaded:
                rgb = loaded.convert("RGB")
                phash = compute_dhash(rgb)
                output = io.BytesIO()
                rgb.save(output, format="JPEG")
                return output.getvalue(), fixture_analysis(perceptual_hash=phash)
        except Exception:
            output = io.BytesIO()
            img = Image.new("RGB", (640, 427), "green")
            img.save(output, format="JPEG")
            return output.getvalue(), fixture_analysis(perceptual_hash=compute_dhash(img))


def authenticate(client, email="admin@may.vn", name="Admin Mây", password="Password123!"):
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    csrf = me.json()["csrf_token"]
    client.headers["X-CSRF-Token"] = csrf
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    if reg.status_code == 409:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200, login.text
        client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        return login.json()["user"]
    assert reg.status_code == 201, reg.text
    client.headers["X-CSRF-Token"] = reg.json()["csrf_token"]
    return reg.json()["user"]


@pytest.fixture
def settings(tmp_path):
    value = Settings(
        _env_file=None,
        database_path=tmp_path / "lens.sqlite3",
        safety_directory=tmp_path / "safety",
        safety_enabled=False,
        vision_enabled=False,
        async_worker_enabled=False,
    )
    initialize_database(value)
    return value


@pytest.fixture
def app(settings):
    return create_app(settings, analyzer=FakeAnalyzer())


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://localhost") as value:
        authenticate(value)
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
