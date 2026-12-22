import datetime as dt
from sqlalchemy import BigInteger, PrimaryKeyConstraint, Date, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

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

    
