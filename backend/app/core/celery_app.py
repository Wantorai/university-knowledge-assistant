
from celery import Celery

from app.core.config import settings


redis_url = (
    f"redis://:{settings.REDIS_PASSWORD.get_secret_value()}"
    f"@localhost:{settings.REDIS_PORT}/0"
)

celery_app = Celery(
    "university_knowledge_assistant",
    broker=redis_url,
    backend=redis_url,
    include=["app.tasks.document_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)
