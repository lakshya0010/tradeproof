from app.celery_app import celery
from app.data.ingest import fetch,upsert,validate
from app.db.session import SessionLocal
import datetime as dt
import json
import redis
from app.config import settings
from app.db.models import Run, RunResult
from app.dsl.schema import StrategySpec
from app.engine.backtest import run_backtest

@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def ingest_symbol(self, symbol:str) ->dict:
    df = fetch(symbol)
    problems = validate(df)
    if problems:
        return {"symbol": symbol, "status": "rejected", "problems": problems}
    with SessionLocal() as db:
        n = upsert(db,df)
    return {"symbol": symbol, "status": "ok", "rows": n}


@celery.task(bind=True)
def run_backtest_task(self, run_id: int):
    bus = redis.Redis.from_url(settings.redis_url)
    channel = f"run:{run_id}"

    def emit(msg:dict):
        bus.publish(channel, json.dumps(msg))

    def progress(pct:float, text:str):
        with SessionLocal() as db:
            db.get(Run,run_id).progress = pct
            db.commit()
        emit({"type": "progress", "pct": pct, "text": text})

    with SessionLocal() as db:
        run = db.get(Run, run_id)
        run.status = "running"
        db.commit()
        params = run.params

    try:
        spec = StrategySpec.model_validate(params["specs"])
        with SessionLocal() as db:
            result = run_backtest(db,spec,dt.date.fromisoformat(params["start"]),params["capital"],progress=progress)
        with SessionLocal() as db:
            db.add(RunResult(run_id=run_id, summary=result))
            run = db.get(Run, run_id)
            run.status, run.progress = "done", 1.0
            run.finished_at = dt.datetime.now(dt.timezone.utc)
            db.commit()
        emit({"type": "final", "status": "done"})

    except Exception as e:
        with SessionLocal() as db:
            run = db.get(Run, run_id)
            run.status, run.error = "failed", str(e)[:500]
            run.finished_at = dt.datetime.now(dt.timezone.utc)
            db.commit()
        emit({"type": "final", "status": "failed"})



