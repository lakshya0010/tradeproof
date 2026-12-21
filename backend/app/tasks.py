import time
from app.celery_app import celery

@celery.task
def slow_add(a:int, b:int) ->int:
    time.sleep(5)
    return a+b

