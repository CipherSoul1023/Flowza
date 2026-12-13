from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "flowza",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.services.dispatch"],
)

celery_app.conf.beat_schedule = {
    "expire-offers-every-15-minutes": {
        "task": "dispatch.expire_offers",
        "schedule": crontab(minute="*/15"),
    },
}

celery_app.conf.timezone = "UTC"
