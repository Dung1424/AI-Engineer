from sqlalchemy import Column, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(String(32), primary_key=True)
    email = Column(String(254), nullable=False, unique=True)
    name = Column(String(80), nullable=False)
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False, default="admin")
    workspace_id = Column(String(64), nullable=False, index=True)
    created_at = Column(String(40), nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    csrf_token = Column(String(64), nullable=False)
    expires_at = Column(String(40), nullable=False)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("owner_id", "fingerprint", "kind"),)
    id = Column(String(32), primary_key=True)
    owner_id = Column(String(64), nullable=False, index=True)
    fingerprint = Column(String(64), nullable=False)
    name = Column(String(180), nullable=False)
    kind = Column(String(16), nullable=False)
    status = Column(String(20), nullable=False)
    revision = Column(Integer, nullable=False)
    engine = Column(String(100), nullable=False)
    original = Column(LargeBinary, nullable=False)
    pages_json = Column(Text, nullable=False)
    fields_json = Column(Text, nullable=False)
    line_items_json = Column(Text, nullable=False, default="[]")
    classified_kind = Column(String(20), nullable=True)
    classification_confidence = Column(String(16), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    approved_by = Column(String(254), nullable=True)
    approved_at = Column(String(40), nullable=True)
    extraction_meta_json = Column(Text, nullable=False, default="{}")
    created_at = Column(String(40), nullable=False)
    updated_at = Column(String(40), nullable=False)


class ReviewEvent(Base):
    __tablename__ = "review_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(
        String(32), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    revision = Column(Integer, nullable=False)
    action = Column(String(20), nullable=False)
    changes_json = Column(Text, nullable=False)
    actor_email = Column(String(254), nullable=True)
    actor_role = Column(String(20), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(String(40), nullable=False)
