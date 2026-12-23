from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Ticket(Base):
    __tablename__ = "tickets"
    owner: Mapped[str] = mapped_column(String(64), primary_key=True)
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    payload: Mapped[str] = mapped_column(Text)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    team_id: Mapped[str] = mapped_column(String(30), default="")
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    note: Mapped[str] = mapped_column(Text, default="")


class Order(Base):
    __tablename__ = "orders"
    owner: Mapped[str] = mapped_column(String(64), primary_key=True)
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    payload: Mapped[str] = mapped_column(Text)
    resolution_status: Mapped[str] = mapped_column(String(30), default="none")
    refund_amount_vnd: Mapped[int] = mapped_column(Integer, default=0)
    voucher_code: Mapped[str] = mapped_column(String(40), default="")


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (UniqueConstraint("owner", "request_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64), index=True)
    request_id: Mapped[str] = mapped_column(String(32))
    payload_hash: Mapped[str] = mapped_column(String(64))
    ticket_id: Mapped[str] = mapped_column(String(20))
    goal: Mapped[str] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(String(10))
    provider: Mapped[str] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30))
    proposal: Mapped[str] = mapped_column(Text, default="{}")
    proposal_hash: Mapped[str] = mapped_column(String(64), default="")
    decision: Mapped[str] = mapped_column(Text, default="{}")
    decision_request_id: Mapped[str] = mapped_column(String(32), default="")
    decision_hash: Mapped[str] = mapped_column(String(64), default="")
    result: Mapped[str] = mapped_column(Text, default="{}")
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[str] = mapped_column(String(40))
    updated_at: Mapped[str] = mapped_column(String(40))


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("run_id", "event_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), index=True)
    event_key: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(30))
    payload: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(40))


class Action(Base):
    __tablename__ = "actions"
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), primary_key=True)
    proposal_hash: Mapped[str] = mapped_column(String(64))
    receipt: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(40))
