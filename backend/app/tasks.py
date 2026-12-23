from app.celery_app import celery
from app.data.ingest import fetch,upsert,validate
from app.db.session import SessionLocal

@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def ingest_symbol(self, symbol:str) ->dict:
    df = fetch(symbol)
    problems = validate(df)
    if problems:
        return {"symbol": symbol, "status": "rejected", "problems": problems}
    with SessionLocal() as db:
        n = upsert(db,df)
    return {"symbol": symbol, "status": "ok", "rows": n}


