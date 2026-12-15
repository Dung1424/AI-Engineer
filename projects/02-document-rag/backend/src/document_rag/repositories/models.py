"""Schema SQLite; chỉ mục là snapshot bất biến, truy vấn có idempotency."""

from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Workspace(Base):
    __tablename__ = "workspaces"
    id = Column(String(64), primary_key=True)
    corpus_revision = Column(Integer, nullable=False, default=0)
    active_index_id = Column(String(32), nullable=True)


class Document(Base):
    __tablename__ = "documents"
    id = Column(String(32), primary_key=True)
    owner_id = Column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    filename = Column(String(180), nullable=False)
    format = Column(String(12), nullable=False)
    sha256 = Column(String(64), nullable=False)
    pages_json = Column(Text, nullable=False)
    character_count = Column(Integer, nullable=False)
    created_at = Column(String(40), nullable=False)
    family_id = Column(String(32), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    is_active = Column(Integer, nullable=False, default=1)
    __table_args__ = (
        UniqueConstraint("owner_id", "sha256", name="uq_document_content"),
        Index(
            "uq_active_family",
            "owner_id",
            "family_id",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
    )


class Chunk(Base):
    __tablename__ = "chunks"
    id = Column(String(80), primary_key=True)
    document_id = Column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    ordinal = Column(Integer, nullable=False)
    page = Column(Integer, nullable=False)
    start = Column(Integer, nullable=False)
    end = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    __table_args__ = (UniqueConstraint("document_id", "ordinal", name="uq_document_chunk"),)


class IndexSnapshot(Base):
    __tablename__ = "indexes"
    id = Column(String(32), primary_key=True)
    owner_id = Column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    corpus_revision = Column(Integer, nullable=False)
    backend = Column(String(30), nullable=False)
    recipe_json = Column(Text, nullable=False)
    chunk_ids_json = Column(Text, nullable=False)
    vector_bytes = Column(LargeBinary, nullable=False)
    row_count = Column(Integer, nullable=False)
    dimension = Column(Integer, nullable=False)
    created_at = Column(String(40), nullable=False)


class Question(Base):
    __tablename__ = "questions"
    id = Column(String(32), primary_key=True)
    owner_id = Column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    request_id = Column(String(80), nullable=False)
    request_hash = Column(String(64), nullable=False)
    parameters_json = Column(Text, nullable=False)
    question = Column(Text, nullable=False)
    mode = Column(String(20), nullable=False)
    index_id = Column(String(32), nullable=False)
    corpus_revision = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False)
    attempt_token = Column(String(32), nullable=False)
    lease_expires_at = Column(String(40), nullable=False)
    result_json = Column(Text, nullable=True)
    used_documents_json = Column(Text, nullable=False, default="[]")
    error_code = Column(String(60), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(String(40), nullable=False)
    completed_at = Column(String(40), nullable=True)
    __table_args__ = (
        UniqueConstraint("owner_id", "request_id", name="uq_question_request"),
        Index(
            "uq_running_question", "owner_id", unique=True, sqlite_where=text("status = 'running'")
        ),
    )


class User(Base):
    __tablename__ = "users"
    id = Column(String(32), primary_key=True)
    email = Column(String(254), nullable=False, unique=True)
    name = Column(String(80), nullable=False)
    password_hash = Column(Text, nullable=False)
    workspace_id = Column(ForeignKey("workspaces.id"), nullable=False, unique=True)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    csrf_token = Column(String(64), nullable=False)
    expires_at = Column(String(40), nullable=False)
