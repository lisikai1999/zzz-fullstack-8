from celery import Celery
from app.config import settings

celery_app = Celery(
    "backtest_tasks",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Shanghai",
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=120,
    worker_max_tasks_per_child=50,
)
