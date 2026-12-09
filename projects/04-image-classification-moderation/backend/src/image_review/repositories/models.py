from sqlalchemy import Column, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ImageRecord(Base):
    __tablename__ = "images"
    __table_args__ = (UniqueConstraint("owner_id", "source_hash"),)
    id = Column(String(32), primary_key=True)
    owner_id = Column(String(64), nullable=False, index=True)
    source_hash = Column(String(64), nullable=False)
    name = Column(String(180), nullable=False)
    content = Column(LargeBinary, nullable=False)
    status = Column(String(16), nullable=False)
    revision = Column(Integer, nullable=False)
    category = Column(String(100), nullable=False)
    reason = Column(Text, nullable=False)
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
    created_at = Column(String(40), nullable=False)
