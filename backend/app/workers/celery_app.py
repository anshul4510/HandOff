from celery import Celery
import os

# Redis URL for Broker and Result Backend
REDIS_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
REDIS_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

# Initialize Celery app
celery_app = Celery(
    "handoff_worker",
    broker=REDIS_BROKER_URL,
    backend=REDIS_RESULT_BACKEND,
    include=['app.workers.tasks']
)

# Optional configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],  # Ignore other content
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    # Example Beat Schedule for Analytics Aggregation
    beat_schedule={
        'aggregate-analytics-every-hour': {
            'task': 'app.workers.tasks.aggregate_analytics_task',
            'schedule': 3600.0, # seconds
        },
    }
)
