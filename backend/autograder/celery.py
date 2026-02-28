"""
Celery configuration for the AutoGrader project.

This module initializes the Celery application, which is the backbone of
our asynchronous grading pipeline. When a student uploads a file, the
Django view creates a Submission record and dispatches a Celery task.
This approach prevents the web server from blocking on CPU-intensive
grading operations (TF-IDF computation, AST parsing, code execution).

Architecture:
  Client → Django API → Redis Broker → Celery Worker → Database Update → WebSocket Notification

Benefits:
  1. Non-blocking API: Upload endpoint returns immediately with a task ID.
  2. Horizontal scaling: Spin up more Celery workers to handle load spikes.
  3. Fault tolerance: Tasks retry on failure; crashed workers don't lose tasks
     (CELERY_TASK_ACKS_LATE = True).
  4. Resource isolation: Grading runs in separate processes, so a slow/crashed
     grading task doesn't affect the web server.
"""
import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'autograder.settings')

app = Celery('autograder')

# Load task-related settings from Django settings (all keys with 'CELERY_' prefix).
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks.py in all installed Django apps.
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task to verify Celery is working. Run: celery -A autograder call autograder.celery.debug_task"""
    print(f'Request: {self.request!r}')
