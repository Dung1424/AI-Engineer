import base64
import io

import pytest
from PIL import Image

from semantic_search.domain.errors import AppError
from semantic_search.providers.worker import sanitize


def test_sanitize_metadata_and_dimensions():
    source = io.BytesIO()
    image = Image.new("RGB", (2000, 1000), "red")
    exif = Image.Exif()
    exif[270] = "private-description"
    image.save(source, "JPEG", exif=exif)
    canonical = base64.b64decode(sanitize(source.getvalue()))
    with Image.open(io.BytesIO(canonical)) as preview:
        assert preview.size == (1280, 640)
        assert not preview.getexif()
        assert preview.format == "JPEG"


@pytest.mark.parametrize("data", [b"", b"not an image", b"<svg/>"])
def test_invalid_image(data):
    with pytest.raises(AppError):
        sanitize(data)


def test_oversized_bytes():
    with pytest.raises(AppError) as error:
        sanitize(b"x" * (5 * 1024 * 1024 + 1))
    assert error.value.status == 413
