import datetime as dt
import pandas as pd
import yfinance as yf
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.db.models import Bar

COLS = ["symbol", "date", "open", "high", "low", "close", "adj_close", "volume"]

def fetch(symbol:str, start: str = "2010-01-01") -> pd.DataFrame:
    df = yf.download(symbol, start=start, auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns={"Open":"open", "High":"high", "Low":"low", "Close":"close",
                   "Adj Close":"adj_close", "Volume":"volume"}).dropna()
    df = df.reset_index().rename(columns={"Date":"date"})
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["symbol"] = symbol
    return df[COLS]

def validate(df: pd.DataFrame)->list[str]:
    problems: list[str] = []
    if df.empty:
        return ["no data"]
    if(df[["open", "high", "low", "close", "adj_close"]] < 0).any().any():
        problems.append("non-positive prices")
    if(df["high"]<df["low"]).any():
        problems.append("high < low")
    if df["date"].duplicated().any():
        problems.append("duplicate dates")
    gaps = pd.Series(pd.to_datetime(df["date"])).diff().dt.days
    if (gaps > 10).any():
        problems.append("gap longer than 10 days")
    return problems

def upsert(db: Session, df:pd.DataFrame, chunk:int = 2000)->int:
    rows = df.to_dict("records")
    for i in range(0, len(rows), chunk):
        stmt = insert(Bar).values(rows[i:i+chunk])
        stmt = stmt.on_conflict_do_update(
            index_elements=["symbol","date"],
            set_={c: stmt.excluded[c] for c in COLS[2:]}
        )
        db.execute(stmt)
    db.commit()
    return len(rows)

