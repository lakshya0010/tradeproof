import datetime as dt
from sqlalchemy import BigInteger, PrimaryKeyConstraint, Date, String, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from sqlalchemy.dialects.postgresql import JSONB

class Bar(Base):
    __tablename__ = "bars"
    symbol: Mapped[str] = mapped_column(String(32))
    date: Mapped[dt.date] = mapped_column(Date)
    open: Mapped[float]
    high: Mapped[float]
    low: Mapped[float]
    close: Mapped[float]
    adj_close: Mapped[float]
    volume: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (PrimaryKeyConstraint("symbol","date"),)

class Run(Base):
    __tablename__ = "runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), default="queued")
    params: Mapped[dict] = mapped_column(JSONB)
    progress: Mapped[float] = mapped_column(default=0.0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class RunResult(Base):
    __tablename__ = "results"
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id"), primary_key=True)
    summary: Mapped[dict] = mapped_column(JSONB)
    
