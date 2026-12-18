from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="member")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    csrf_token: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class Profile(Base):
    __tablename__ = "profiles"
    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, default=0)
    preferred_categories_json: Mapped[str] = mapped_column(Text, default="[]")


class ItemState(Base):
    __tablename__ = "item_states"
    __table_args__ = (CheckConstraint("views >= 0 AND views <= 3"),)
    owner_id: Mapped[str] = mapped_column(ForeignKey("profiles.owner_id"), primary_key=True)
    item_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    views: Mapped[int] = mapped_column(Integer, default=0)
    liked: Mapped[bool] = mapped_column(Boolean, default=False)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[str] = mapped_column(String(40), default="")


class FeedbackEvent(Base):
    __tablename__ = "feedback_events"
    __table_args__ = (UniqueConstraint("owner_id", "request_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("profiles.owner_id"), index=True)
    request_id: Mapped[str] = mapped_column(String(32))
    payload_hash: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(20))
    details: Mapped[str] = mapped_column(Text)
    applied_revision: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[str] = mapped_column(String(40))


class CustomCatalogItem(Base):
    __tablename__ = "custom_catalog_items"
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    category_label: Mapped[str] = mapped_column(String(60), nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    minutes: Mapped[int] = mapped_column(Integer, default=5)
    level: Mapped[str] = mapped_column(String(40), default="Cơ bản")
    created_by: Mapped[str] = mapped_column(String(160), default="")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class RecommendationPolicy(Base):
    __tablename__ = "recommendation_policies"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    content_weight: Mapped[float] = mapped_column(Float, default=0.60)
    collaborative_weight: Mapped[float] = mapped_column(Float, default=0.30)
    popular_weight: Mapped[float] = mapped_column(Float, default=0.10)
    diversity_lambda: Mapped[float] = mapped_column(Float, default=0.78)
    negative_penalty: Mapped[float] = mapped_column(Float, default=0.35)
    cold_item_boost: Mapped[float] = mapped_column(Float, default=0.08)
    recency_half_life_days: Mapped[float] = mapped_column(Float, default=14.0)
    updated_at: Mapped[str] = mapped_column(String(40), default="")
    updated_by: Mapped[str] = mapped_column(String(160), default="")


class RecommendationImpression(Base):
    __tablename__ = "recommendation_impressions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    request_id: Mapped[str] = mapped_column(String(32), nullable=False)
    item_id: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    mode: Mapped[str] = mapped_column(String(20), nullable=False)
    effective_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    is_cold_item: Mapped[bool] = mapped_column(Boolean, default=False)
    clicked: Mapped[bool] = mapped_column(Boolean, default=False)
    liked: Mapped[bool] = mapped_column(Boolean, default=False)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
