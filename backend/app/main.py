from celery.result import AsyncResult
from fastapi import FastAPI
from app.celery_app import celery
import datetime as dt
from fastapi import Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.data.symbols import SYMBOLS
from app.db.models import Bar, Run, RunResult
from app.db.session import get_db, SessionLocal
from app.tasks import ingest_symbol, run_backtest_task
from app.data.loader import load_ohlc
from app.dsl.evaluate import collect_operands, eval_rule, eval_operand, generate_signals, label
from app.dsl.schema import IndicatorOperand, StrategySpec
from pydantic import BaseModel
from pydantic import Field
from app.engine.backtest import run_backtest
import json
import redis.asyncio as aioredis
from app.config import settings



app = FastAPI(title = "TradeProof")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status":"ok"}


class PreviewRequest(BaseModel):
    spec: StrategySpec
    symbol: str



class BacktestRequest(BaseModel):
    spec: StrategySpec
    start: dt.date = dt.date(2015, 1, 1)
    capital: float = Field(1_000_000, gt=10_000, le=1_000_000_000)

@app.post("/backtest")          
def backtest(req: BacktestRequest, db: Session = Depends(get_db)):
    unknown = [s for s in req.spec.universe if s not in SYMBOLS]
    if unknown:
        raise HTTPException(422, f"unknown symbols: {unknown}")
    try:
        return run_backtest(db, req.spec, req.start, req.capital)
    except ValueError as e:
        raise HTTPException(422, str(e))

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

@app.post("/strategies/validate")
def validate_strategy(spec: StrategySpec):
    unknown = [s for s in spec.universe if s not in SYMBOLS]
    if unknown:
        raise HTTPException(422, f"unknown symbols: {unknown}")
    return {"ok": True}

@app.post("/strategies/preview")
def preview(req: PreviewRequest, db: Session = Depends(get_db)):
    df = load_ohlc(db, req.symbol)
    if df.empty:
        raise HTTPException(404, "no data for symbol")
    entry, exit_ = generate_signals(req.spec, df)
    overlays = {}
    for op in [*collect_operands(req.spec.entry), *collect_operands(req.spec.exit)]:
        if isinstance(op,IndicatorOperand) and op.name in ("sma", "ema"):
            key = label(op)
            if key not in overlays:
                s = eval_operand(op, df).dropna()
                overlays[key] = [{"time": d.isoformat(), "value": round(float(v), 2)}
                                 for d, v in s.items()]
    return {
        "entries": [d.isoformat() for d in df.index[entry.values]],
        "exits": [d.isoformat() for d in df.index[exit_.values]],
        "overlays": overlays,
    }

@app.post("/runs/backtest", status_code=202)
def create_backtest_run(req: BacktestRequest, db: Session = Depends(get_db)):
    unknown = [s for s in req.spec.universe if s not in SYMBOLS]
    if unknown:
        raise HTTPException(422, f"unknown symbols: {unknown}")
    run = Run(kind = "backtest", params = {
        "spec": req.spec.model_dump(mode="json"),
        "start": req.start.isoformat(), "capital": req.capital,
    })
    db.add(run)
    db.commit()
    run_backtest_task.delay(run.id)
    return {"run_id": run.id}

@app.get("/runs/{run_id}")
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(Run,run_id)
    if run is None:
        raise HTTPException(404, "run not found")
    out = {"id": run.id, "kind": run.kind, "status": run.status,
           "progress": run.progress, "error": run.error}
    if run.status == "done":
        out["result"] = db.get(RunResult, run_id).summary
    return out

@app.websocket("/ws/runs/{run_id}")
async def ws_run(ws: WebSocket, run_id:int):
    await ws.accept()
    bus = aioredis.from_url(settings.redis_url)
    pubsub = bus.pubsub()
    await pubsub.subscribe(f"run:{run_id}")  
    try:
        with SessionLocal() as db:
            run = db.get(Run, run_id)
            status = run.status if run else None
        if status is None:
            await ws.send_json({"type": "final", "status": "failed"})
            return
        if status in ("done", "failed"):             # finished before we connected
            await ws.send_json({"type": "final", "status": status})
            return
        async for msg in pubsub.listen():
            if msg["type"] != "message":
                continue
            data = json.loads(msg["data"])
            await ws.send_json(data)
            if data["type"] == "final":
                break
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe()
        await pubsub.aclose()
        await bus.aclose()
    
