from alembic import context

from document_intake.config import Settings
from document_intake.database import create_database
from document_intake.repositories.models import Base

supplied = context.config.attributes.get("engine")
engine = supplied or create_database(Settings().database_path)[0]
try:
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=Base.metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
finally:
    if supplied is None:
        engine.dispose()
