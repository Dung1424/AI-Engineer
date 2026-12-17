import io
import subprocess

import pytest
from conftest import fixture_analysis
from PIL import Image

from image_review.config import BACKEND_ROOT
from image_review.domain.errors import AppError
from image_review.domain.policy import evaluate
from image_review.domain.schemas import Safety
from image_review.providers.image_worker import measure_quality, sanitize
from image_review.providers.safety import assess_safety
from image_review.services.analysis import AnalysisService


def image_bytes(size=(640, 427), color="green", format="PNG", exif=None):
    output = io.BytesIO()
    kwargs = {"exif": exif} if exif is not None else {}
    Image.new("RGB", size, color).save(output, format=format, **kwargs)
    return output.getvalue()


def test_orientation_metadata_and_canonical_bytes():
    exif = Image.Exif()
    exif[274] = 6
    exif[270] = "Private metadata"
    normalized, data = sanitize(image_bytes(size=(300, 500), format="JPEG", exif=exif))
    assert normalized.size == (500, 300)
    with Image.open(io.BytesIO(data)) as saved:
        assert saved.format == "JPEG"
        assert not saved.getexif()
        assert "exif" not in saved.info


def test_alpha_flattened_and_large_image_resized():
    output = io.BytesIO()
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(output, format="PNG")
    image, _ = sanitize(output.getvalue())
    assert image.getpixel((0, 0)) == (255, 255, 255)
    image, _ = sanitize(image_bytes(size=(3000, 1000)))
    assert max(image.size) == 2560


@pytest.mark.parametrize(
    "data", [b"invalid", b"<svg><script>alert(1)</script></svg>", image_bytes(format="BMP")]
)
def test_invalid_and_unsupported_images_rejected(data):
    with pytest.raises(AppError):
        sanitize(data)


def test_animation_rejected():
    output = io.BytesIO()
    first = Image.new("RGB", (10, 10), "white")
    second = Image.new("RGB", (10, 10), "black")
    first.save(output, format="PNG", save_all=True, append_images=[second], duration=100)
    with pytest.raises(AppError) as raised:
        sanitize(output.getvalue())
    assert raised.value.code == "animated_image"


@pytest.mark.parametrize("color,expected", [("black", "dark_image"), ("white", "bright_image")])
def test_quality_policy_is_not_a_content_safety_model(color, expected):
    image = Image.new("RGB", (100, 100), color)
    analysis = fixture_analysis()
    policy, signals, recommendation, risk_score, priority, sensitive_blur = evaluate(
        measure_quality(image), analysis.safety
    )
    codes = {signal.code for signal in signals}
    assert {expected, "small_image", "low_detail", "content_not_assessed"} <= codes
    assert recommendation == "check_quality"
    assert policy.version == "local-v3"
    assert risk_score >= 60
    assert priority in {"high", "critical"}
    assert sensitive_blur is False


def test_content_flag_low_score_and_unavailable_are_distinct(tmp_path):
    analysis = fixture_analysis()
    for score, expected in [(0.9, "content_flag"), (0.1, "content_scope")]:
        safety = Safety(status="ready", model="fake", nsfw_score=score, message="test")
        _, signals, _, _, _, sensitive_blur = evaluate(analysis.quality, safety)
        assert expected in {signal.code for signal in signals}
        assert sensitive_blur is (expected == "content_flag")
    missing = assess_safety(Image.new("RGB", (224, 224)), True, tmp_path)
    assert missing.status == "unavailable"
    assert missing.nsfw_score is None


def test_subprocess_timeout_and_slot_release(settings, monkeypatch):
    analyzer = AnalysisService(settings)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 1)

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(AppError) as raised:
        analyzer.run(b"test")
    assert raised.value.code == "analysis_timeout"
    assert analyzer.slot.acquire(blocking=False)
    analyzer.slot.release()


def test_local_triage_subprocess_is_deterministic_on_reanalysis(settings):
    service = AnalysisService(settings)
    data = (BACKEND_ROOT / "data/samples/flower.jpg").read_bytes()
    canonical, analysis = service.run(data)
    assert len(analysis.perceptual_hash) == 16
    assert analysis.qr.found is False
    assert analysis.safety.status == "not_configured"
    same, repeated = service.run(canonical, canonical=True)
    assert canonical == same
    assert analysis.perceptual_hash == repeated.perceptual_hash
    assert analysis.quality == repeated.quality
