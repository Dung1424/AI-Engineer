from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import func, select

from support_chat.cli import initialize_database
from support_chat.database import create_database
from support_chat.repositories.models import Base, Order


def test_migration_matches_models_and_seed_is_idempotent(settings):
    initialize_database(settings)
    engine, session_factory = create_database(settings.database_path)
    try:
        with engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
        with session_factory() as session:
            assert session.scalar(select(func.count()).select_from(Order)) == 2
    finally:
        engine.dispose()


def test_live_is_not_confused_with_model_readiness(settings):
    from fastapi.testclient import TestClient

    from support_chat.main import create_app

    with TestClient(
        create_app(settings.model_copy(update={"default_provider": "ollama"})),
        base_url="http://localhost",
    ) as client:
        assert client.get("/api/health/live").status_code == 200
        ready = client.get("/api/health/ready")
        assert ready.status_code == 503
        assert ready.json()["provider"]["state"] == "not_configured"
