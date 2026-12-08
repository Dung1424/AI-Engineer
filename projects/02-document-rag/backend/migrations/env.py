"""Migration chạy trước server; metadata không được tự create_all khi nhận request."""

from alembic import context

from document_rag.config import Settings
from document_rag.database import create_database
from document_rag.repositories.models import Base

config = context.config
target_metadata = Base.metadata


def run_migrations():
    supplied = config.attributes.get("engine")
    engine = supplied or create_database(Settings().database_path)[0]
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata, render_as_batch=True
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        if supplied is None:
            engine.dispose()


run_migrations()
