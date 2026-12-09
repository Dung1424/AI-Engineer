from alembic import context

from image_review.config import Settings
from image_review.database import create_database
from image_review.repositories.models import Base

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
