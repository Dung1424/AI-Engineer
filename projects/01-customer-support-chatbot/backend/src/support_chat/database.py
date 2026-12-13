"""Engine/session và transaction ngắn; không giữ khóa trong lúc đợi LLM."""

from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from support_chat.domain.errors import AppError


def create_database(path, busy_timeout_ms=5000):
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        URL.create("sqlite", database=str(path)),
        connect_args={"check_same_thread": False, "timeout": busy_timeout_ms / 1000},
    )

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
        connection.execute("PRAGMA synchronous=FULL")

    return engine, sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def write_transaction(session_factory):
    with session_factory() as session:
        try:
            # SQLite chỉ có một writer; đọc/kiểm điều kiện bên trong khóa này.
            session.execute(text("BEGIN IMMEDIATE"))
            yield session
            session.commit()
        except OperationalError as exc:
            session.rollback()
            if "locked" in str(exc.orig).lower() or "busy" in str(exc.orig).lower():
                raise AppError(
                    "database_busy", "Database đang bận. Chờ rồi thử lại cùng mã yêu cầu.", 503
                ) from exc
            raise
        except BaseException:
            session.rollback()
            raise


def configure_journal(engine):
    """Chỉ gọi trong init-db, ngoài transaction của ứng dụng."""
    connection = engine.raw_connection()
    try:
        mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode.lower() != "wal":
            raise RuntimeError("Chưa bật được WAL cho database file.")
    finally:
        connection.close()
