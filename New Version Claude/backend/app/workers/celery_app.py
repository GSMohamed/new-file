from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "dde",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_time_limit=1800,   # 30 min hard cap for huge datasets
    worker_max_tasks_per_child=50,
)