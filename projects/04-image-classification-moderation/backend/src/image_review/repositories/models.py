from sqlalchemy import Column, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(String(32), primary_key=True)
    email = Column(String(254), nullable=False, unique=True, index=True)
    name = Column(String(80), nullable=False)
    password_hash = Column(Text, nullable=False)
    role = Column(String(24), nullable=False, default="admin")
    workspace_id = Column(String(64), nullable=False, index=True)
    created_at = Column(String(40), nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash = Column(String(64), primary_key=True)
    user_id = Column(String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    csrf_token = Column(String(64), nullable=False)
    expires_at = Column(String(40), nullable=False, index=True)


class WorkspacePolicy(Base):
    __tablename__ = "workspace_policies"
    workspace_id = Column(String(64), primary_key=True)
    policy_json = Column(Text, nullable=False)
    updated_by = Column(String(254), nullable=True)
    updated_at = Column(String(40), nullable=False)


class ImageRecord(Base):
    __tablename__ = "images"
    __table_args__ = (UniqueConstraint("owner_id", "source_hash"),)
    id = Column(String(32), primary_key=True)
    owner_id = Column(String(64), nullable=False, index=True)
    source_hash = Column(String(64), nullable=False)
    perceptual_hash = Column(String(32), nullable=False, default="", index=True)
    name = Column(String(180), nullable=False)
    content = Column(LargeBinary, nullable=False)
    status = Column(String(16), nullable=False)
    revision = Column(Integer, nullable=False)
    category = Column(String(100), nullable=False)
    reason = Column(Text, nullable=False)
    risk_score = Column(Integer, nullable=False, default=0)
    priority = Column(String(16), nullable=False, default="normal")
    processing_state = Column(String(16), nullable=False, default="done")
    processing_stage = Column(String(32), nullable=False, default="")
    processing_error = Column(Text, nullable=False, default="")
    reviewed_by = Column(String(254), nullable=True)
    reviewed_at = Column(String(40), nullable=True)
    created_at = Column(String(40), nullable=False)
    updated_at = Column(String(40), nullable=False)


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"
    id = Column(String(32), primary_key=True)
    image_id = Column(
        String(32), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id = Column(String(64), nullable=False, index=True)
    job_type = Column(String(24), nullable=False, default="initial")
    status = Column(String(16), nullable=False, default="queued")
    stage = Column(String(32), nullable=False, default="")
    expected_revision = Column(Integer, nullable=True)
    force_vision = Column(Integer, nullable=False, default=0)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=2)
    lease_until = Column(String(40), nullable=True)
    last_error = Column(Text, nullable=False, default="")
    actor_email = Column(String(254), nullable=True)
    actor_role = Column(String(24), nullable=True)
    created_at = Column(String(40), nullable=False)
    updated_at = Column(String(40), nullable=False)


class AnalysisRecord(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(
        String(32), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True
    )
    payload_json = Column(Text, nullable=False)
    created_at = Column(String(40), nullable=False)


class ReviewEvent(Base):
    __tablename__ = "review_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(
        String(32), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    revision = Column(Integer, nullable=False)
    action = Column(String(24), nullable=False)
    changes_json = Column(Text, nullable=False)
    actor_email = Column(String(254), nullable=True)
    actor_role = Column(String(24), nullable=True)
    created_at = Column(String(40), nullable=False)
