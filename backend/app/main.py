from celery.result import AsyncResult
from fastapi import FastAPI
from app.celery_app import celery
import datetime as dt
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.data.symbols import SYMBOLS
from app.db.models import Bar
from app.db.session import get_db
from app.tasks import ingest_symbol


app = FastAPI(title = "TradeProof")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/admin/ingest")
def ingest_all():
    ids = [ingest_symbol.delay(s).id for s in SYMBOLS]
    return {"queued": len(ids)}

@app.get("/symbols")
def symbols(db: Session = Depends(get_db)):
    q = select(Bar.symbol, func.min(Bar.date), func.max(Bar.date), func.count()).group_by(Bar.symbol).order_by(Bar.symbol)
    return [{"symbol": s, "first": a, "last": b, "rows": n} for s,a,b,n in db.execute(q)]

@app.get("/bars/{symbol}")
def bars(symbol: str, start: dt.date | None = None, end: dt.date | None = None, db: Session = Depends(get_db)):
    q = select(Bar).where(Bar.symbol == symbol).order_by(Bar.date)
    if start: q = q.where(Bar.date>=start)
    if end: q = q.where(Bar.date <= end)
    return [{"time": b.date.isoformat(), "open": b.open, "high": b.high,
             "low": b.low, "close":b.close, "adj_close": b.adj_close,
             "volume":b.volume} for b in db.scalars(q)]



