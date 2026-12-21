import pytest
from fastapi.testclient import TestClient

from recommendation.cli import build_model, initialize_database
from recommendation.config import Settings
from recommendation.main import create_app


@pytest.fixture
def system(tmp_path):
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "test.sqlite3",
        model_path=tmp_path / "model.json",
    )
    initialize_database(settings)
    build_model(settings)
    app = create_app(settings)
    with TestClient(app, base_url="http://localhost") as client:
        yield client, app, settings
