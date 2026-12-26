import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Bar

def load_ohlc(db: Session, symbol: str) -> pd.DataFrame:
    rows = db.execute(
        select(Bar.date, Bar.open, Bar.high, Bar.low, Bar.close, Bar.adj_close, Bar.volume)
        .where(Bar.symbol == symbol).order_by(Bar.date)
        ).all()
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "adj_close", "volume"])
    df = df.set_index("date")
    f = df["adj_close"] / df["close"]
    return pd.DataFrame({
        "open": df["open"] * f, "high": df["high"] * f, "low": df["low"] * f,
        "close": df["adj_close"], "volume": df["volume"],
    })

