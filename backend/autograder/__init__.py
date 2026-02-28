# Import celery app so it's available when Django starts.
# This ensures the @shared_task decorator uses the correct app.
from .celery import app as celery_app

__all__ = ('celery_app',)
