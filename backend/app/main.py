from celery.result import AsyncResult
from fastapi import FastAPI
from app.celery_app import celery
from app.tasks import slow_add

app = FastAPI(title = "TradeProof")

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/demo/add")
def demo_add(a:int, b:int):
    task = slow_add.delay(a,b)
    return {"task_id": task.id}

@app.get("/demo/result/{task_id}")
def demo_result(task_id:str):
    r = AsyncResult(task_id, app = celery)
    return {"state": r.state, "result": r.result if r.ready() else None}

